/**
 * Example integration for the classroom creation dialog
 * 
 * This file shows how to fetch teachers from the Flask backend
 * and integrate with the classroom creation dialog component.
 */

// API configuration
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000';

/**
 * Fetch all teachers from the backend
 */
export async function fetchTeachers(search?: string) {
  try {
    const params = new URLSearchParams();
    if (search) {
      params.append('search', search);
    }
    
    const response = await fetch(`${API_BASE_URL}/api/users/teachers?${params}`);
    
    if (!response.ok) {
      throw new Error(`Failed to fetch teachers: ${response.statusText}`);
    }
    
    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || 'Failed to fetch teachers');
    }
    
    return data.data; // Array of teacher objects
  } catch (error) {
    console.error('Error fetching teachers:', error);
    throw error;
  }
}

/**
 * Create a new classroom
 */
export async function createClassroom(classroomData: {
  name: string;
  description?: string;
  major?: string;
  academicYear: string;
  instructorId: string;
}) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/classrooms/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        name: classroomData.name,
        description: classroomData.description,
        major: classroomData.major,
        academic_year: classroomData.academicYear,
        instructor_id: classroomData.instructorId,
      }),
    });
    
    if (!response.ok) {
      throw new Error(`Failed to create classroom: ${response.statusText}`);
    }
    
    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || 'Failed to create classroom');
    }
    
    return data.data; // Created classroom object
  } catch (error) {
    console.error('Error creating classroom:', error);
    throw error;
  }
}

/**
 * Example usage in a React component:
 * 
 * import { fetchTeachers, createClassroom } from '@/lib/api-client';
 * import { useQuery, useMutation } from '@tanstack/react-query';
 * 
 * function ClassroomCreationExample() {
 *   // Fetch teachers
 *   const { data: teachers, isLoading } = useQuery({
 *     queryKey: ['teachers'],
 *     queryFn: () => fetchTeachers(),
 *   });
 * 
 *   // Create classroom mutation
 *   const createMutation = useMutation({
 *     mutationFn: createClassroom,
 *     onSuccess: () => {
 *       // Handle success (close dialog, show toast, etc.)
 *     },
 *   });
 * 
 *   const handleSubmit = (data) => {
 *     createMutation.mutate({
 *       name: data.name,
 *       description: data.description,
 *       major: data.major,
 *       academicYear: data.academicYear,
 *       instructorId: data.instructorId,
 *     });
 *   };
 * 
 *   return (
 *     <ClassroomCreationDialog
 *       teachers={teachers || []}
 *       onSubmit={handleSubmit}
 *       isLoading={createMutation.isPending}
 *     />
 *   );
 * }
 */
