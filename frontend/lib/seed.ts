import { auth } from "./auth";
import { prisma } from "./db";
import { Major } from "@prisma-client/enums";

export async function seed() {
  const users = [
    {
      name: "Admin Test",
      email: "admin@test.com",
      password: "Admin12345!",
      role: "admin",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=Admin Test",
    },
    {
      name: "Prof Test",
      email: "prof@test.com",
      password: "Prof12345!",
      role: "teacher",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=Prof Test",
    },
    {
      name: "Elhoucine OUASSAM",
      email: "elhoucine.ouassam@example.com",
      password: "password123",
      role: "teacher",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=Elhoucine OUASSAM",
    },
    {
      name: "Hind Ait Mait",
      email: "hind.aitmait@example.com",
      password: "password123",
      role: "teacher",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=Hind Ait Mait",
    },
    {
      name: "Oussama Smimite",
      email: "oussama.smimite@example.com",
      password: "password123",
      role: "teacher",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=Oussama Smimite",
    },
    {
      name: "BASMA SAAD",
      email: "basma.saad@example.com",
      password: "password123",
      role: "teacher",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=BASMA SAAD",
    },
    {
      name: "Zahra EL MAJOUTI",
      email: "zahra.elmajouti@example.com",
      password: "password123",
      role: "teacher",
      image: "https://api.dicebear.com/9.x/thumbs/svg?seed=Zahra EL MAJOUTI",
    },
  ];

  console.log("Seeding users...");
  for (const user of users) {
    try {
      await auth.api.signUpEmail({
        body: user,
      });
      console.log(`Created user: ${user.name}`);
    } catch (error) {
      console.error(`Failed to create user ${user.name}:`, error);
    }
  }

  // Get all teachers
  const teachers = await prisma.user.findMany({
    where: { role: "teacher" },
  });

  if (teachers.length === 0) {
    console.error("No teachers found to assign to classrooms.");
    return;
  }

  const classrooms = [
    {
      name: "JEE",
      description: "Java Enterprise Edition development",
      major: "IL",
      academicYear: "2024-2025",
    },
    {
      name: "G. P. et Génie logiciel",
      description: "Project Management and Software Engineering",
      major: "IL",
      academicYear: "2024-2025",
    },
    {
      name: "POO en C++ & Applications",
      description: "Object Oriented Programming in C++",
      major: "IL",
      academicYear: "2024-2025",
    },
    {
      name: "Compilation",
      description: "Compiler design and implementation",
      major: "IL",
      academicYear: "2024-2025",
    },
    {
      name: "Programmation Python",
      description: "Advanced Python programming",
      major: "SDBDIA",
      academicYear: "2024-2025",
    },
    {
      name: "Recherche opérationnelle",
      description: "Operations Research and Optimization",
      major: "MGSI",
      academicYear: "2024-2025",
    },
  ];

  console.log("Seeding classrooms...");
  for (const classroom of classrooms) {
    const randomTeacher = teachers[Math.floor(Math.random() * teachers.length)];
    try {
      await prisma.classroom.create({
        data: {
          ...classroom,
          major: classroom.major as Major,
          instructorId: randomTeacher.id,
        },
      });
      console.log(`Created classroom: ${classroom.name} (Instructor: ${randomTeacher.name})`);
    } catch (error) {
      console.error(`Failed to create classroom ${classroom.name}:`, error);
    }
  }

  console.log("Seeding completed!");
}

seed();
