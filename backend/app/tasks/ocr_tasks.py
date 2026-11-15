import os
import logging
import json
import uuid
import requests
from app.config.rq import celery
from app.config.database import db
from app.models.exam import Exam
from app.models.section import Section, SectionType
from app.models.question import Question, QuestionType

logger = logging.getLogger(__name__)

# JSON Schema for structured exam parsing via OCR document_annotation_format
EXAM_STRUCTURE_SCHEMA = {
    "type": "object",
    "title": "ExamStructure",
    "properties": {
        "sections": {
            "type": "array",
            "description": "Array of exam sections (QCM, Exercises, etc.)",
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Section title (e.g., 'QCM', 'Exercise 1')"
                    },
                    "type": {
                        "type": "string",
                        "enum": ["qcm", "written", "mixed"],
                        "description": "Type of section"
                    },
                    "points": {
                        "type": "number",
                        "description": "Points allocated to this section"
                    },
                    "questions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "questionNumber": {
                                    "type": "string",
                                    "description": "Question number (e.g., '1', '1.a', '2.3')"
                                },
                                "question": {
                                    "type": "string",
                                    "description": "The complete question text including all context, formulas (in LaTeX or markdown), code blocks, and the actual question. Questions can be multiline and may span multiple paragraphs."
                                },
                                "points": {
                                    "type": "number",
                                    "description": "Points allocated to this specific question"
                                },
                                "questionType": {
                                    "type": "string",
                                    "enum": ["mcq", "open", "algorithm", "proof", "calculation", "truefalse", "shortanswer"],
                                    "description": "Type of question"
                                },
                                "options": {
                                    "type": "array",
                                    "description": "For MCQ questions: Extract all options AND determine which ones are correct. Use multiple methods: 1) Look for answer keys, checked boxes (☑,✓,✔), circles (●), asterisks (*), or bold/highlighted correct answers in the document. 2) If no visual indicators exist, ANALYZE the question content and options using your knowledge to determine the technically correct answer(s). For programming/technical questions, evaluate based on correctness of concepts, syntax, and logic. You MUST set isCorrect=true for at least one option per question.",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "id": {
                                                "type": "string",
                                                "description": "Option identifier (A, B, C, D, etc.)"
                                            },
                                            "text": {
                                                "type": "string",
                                                "description": "Option text with full content (supports Markdown/LaTeX)"
                                            },
                                            "isCorrect": {
                                                "type": "boolean",
                                                "description": "REQUIRED: Set to true if this is the correct answer. Determine by: (a) Visual markers in document (checkmarks, answer keys), OR (b) Analyzing the question and using your knowledge to identify the technically correct answer. For programming questions, verify syntax, logic, and concepts. Default to false only if genuinely uncertain after analysis."
                                            }
                                        },
                                        "required": ["id", "text", "isCorrect"]
                                    }
                                },
                                "subQuestions": {
                                    "type": "array",
                                    "description": "Nested sub-questions (for questions with multiple parts)",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "questionNumber": {
                                                "type": "string"
                                            },
                                            "question": {
                                                "type": "string"
                                            },
                                            "points": {
                                                "type": "number"
                                            },
                                            "questionType": {
                                                "type": "string"
                                            }
                                        },
                                        "required": ["question"]
                                    }
                                }
                            },
                            "required": ["question"]
                        }
                    }
                },
                "required": ["title", "type", "questions"]
            }
        }
    },
    "required": ["sections"]
}

@celery.task(bind=True)
def process_exam_ocr(self, exam_id):
    """
    Process an exam PDF using Mistral OCR and structured outputs.
    Parses exam into sections and questions, stores them in DB.
    """
    exam = Exam.query.get(exam_id)
    if not exam:
        logger.error(f"Exam {exam_id} not found")
        return

    if not exam.pdf_url:
        logger.error(f"Exam {exam_id} has no PDF URL")
        return

    try:
        api_key = os.getenv("MISTRAL_API_KEY")
        if not api_key:
            logger.error("MISTRAL_API_KEY not set")
            return
        
        logger.info(f"Starting OCR with structured parsing for exam {exam_id} using URL {exam.pdf_url}")
        
        # Make direct HTTP request to Mistral OCR API
        ocr_url = "https://api.mistral.ai/v1/ocr"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        
        payload = {
            "model": "mistral-ocr-latest",
            "document": {
                "type": "document_url",
                # "document_url": "https://s3.tebi.io/ensiasd-corrections/cpp_qcm_exam.pdf"
                "document_url": exam.pdf_url
            },
            "document_annotation_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "exam_structure_schema",
                    "schema": EXAM_STRUCTURE_SCHEMA,
                    "strict": False
                }
            },
            "include_image_base64": True  # Include base64 images for embedding in markdown
        }
        
        logger.info(f"Sending OCR request to Mistral API...")
        response = requests.post(ocr_url, headers=headers, json=payload, timeout=120)
        
        if response.status_code != 200:
            logger.error(f"OCR API error: {response.status_code} - {response.text}")
            raise Exception(f"OCR API failed with status {response.status_code}")
        
        ocr_data = response.json()
        logger.info(f"OCR Response received. Keys: {list(ocr_data.keys())}")
        
        # Extract markdown content from ALL pages for transcript
        markdown_content = ""
        if "pages" in ocr_data:
            logger.info(f"Processing {len(ocr_data['pages'])} pages")
            for page_idx, page in enumerate(ocr_data["pages"]):
                page_markdown = page.get("markdown", "")
                
                # Replace image placeholders with base64 embedded images
                images = page.get("images", [])
                if images:
                    logger.info(f"Page {page_idx + 1}: Found {len(images)} images to embed")
                    for img in images:
                        # Image placeholder format: ![img-0.jpeg](img-0.jpeg)
                        img_name = img.get("name", "")
                        img_base64 = img.get("image_base64", "")
                        
                        if img_name and img_base64:
                            # Replace placeholder with base64 data URI
                            placeholder = f"![{img_name}]({img_name})"
                            
                            # Determine image format from name
                            img_format = "png"  # default
                            if img_name.lower().endswith(('.jpg', '.jpeg')):
                                img_format = "jpeg"
                            elif img_name.lower().endswith('.png'):
                                img_format = "png"
                            elif img_name.lower().endswith('.gif'):
                                img_format = "gif"
                            elif img_name.lower().endswith('.webp'):
                                img_format = "webp"
                            
                            # Create base64 data URI
                            base64_image = f"![{img_name}](data:image/{img_format};base64,{img_base64})"
                            page_markdown = page_markdown.replace(placeholder, base64_image)
                            logger.info(f"  Replaced {img_name} with base64 data URI")
                
                markdown_content += f"--- Page {page_idx + 1} ---\n\n{page_markdown}\n\n"

        # Save raw transcript
        exam.exam_transcript = markdown_content.strip()
        logger.info(f"Saved transcript with {len(markdown_content)} characters")
        
        # Extract structured data from document_annotation
        structured_data = ocr_data.get("document_annotation")
        
        if not structured_data:
            logger.warning(f"No structured data extracted for exam {exam_id}, saving transcript only")
            db.session.commit()
            return
        
        # Parse if it's a string (Mistral API returns it as a JSON string)
        if isinstance(structured_data, str):
            logger.info("Parsing structured data from JSON string")
            structured_data = json.loads(structured_data)
        
        logger.info(f"Structured data successfully parsed")
        if isinstance(structured_data, dict):
            sections_count = len(structured_data.get("sections", []))
            logger.info(f"Found {sections_count} sections in structured data")
        
        # Step 3: Save structured data to database
        total_questions = 0
        total_sub_questions = 0
        
        for section_idx, section_data in enumerate(structured_data.get('sections', [])):
            section = Section(
                id=str(uuid.uuid4()),
                exam_id=exam_id,
                title=section_data.get('title', f'Section {section_idx + 1}'),
                type=section_data.get('type', 'written'),
                order=section_idx,
                points=section_data.get('points')
            )
            db.session.add(section)
            
            questions_in_section = section_data.get('questions', [])
            logger.info(f"Processing section '{section.title}' with {len(questions_in_section)} questions")
            
            # Process questions
            for question_idx, question_data in enumerate(questions_in_section):
                options = question_data.get('options') if question_data.get('questionType') == 'mcq' else None
                
                question = Question(
                    id=str(uuid.uuid4()),
                    exam_id=exam_id,
                    section_id=section.id,
                    question_number=question_data.get('questionNumber', str(question_idx + 1)),
                    order=question_idx,
                    text=question_data.get('question', ''),
                    question_type=question_data.get('questionType', QuestionType.open),
                    points=question_data.get('points', 1.0),
                    options=options
                )
                db.session.add(question)
                total_questions += 1
                
                # Process sub-questions
                sub_questions = question_data.get('subQuestions', [])
                for sub_idx, sub_question_data in enumerate(sub_questions):
                    sub_question = Question(
                        id=str(uuid.uuid4()),
                        exam_id=exam_id,
                        section_id=section.id,
                        parent_question_id=question.id,
                        question_number=sub_question_data.get('questionNumber', f'{question.question_number}.{sub_idx + 1}'),
                        order=sub_idx,
                        text=sub_question_data.get('question', ''),
                        question_type=sub_question_data.get('questionType', QuestionType.open),
                        points=sub_question_data.get('points', 0.5)
                    )
                    db.session.add(sub_question)
                    total_sub_questions += 1
        
        db.session.commit()
        logger.info(f"Successfully saved exam {exam_id}: {len(structured_data.get('sections', []))} sections, {total_questions} questions, {total_sub_questions} sub-questions")
        
    except Exception as e:
        logger.error(f"Error processing OCR for exam {exam_id}")
        logger.error(str(e).encode('utf-8', errors='replace').decode('utf-8'))
        db.session.rollback()
        raise self.retry(exc=e, countdown=60, max_retries=3)
