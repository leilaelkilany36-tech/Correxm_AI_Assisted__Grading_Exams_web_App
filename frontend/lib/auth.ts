import { betterAuth, z } from "better-auth";
import { prismaAdapter } from "better-auth/adapters/prisma";
import { prisma } from "./db";
import { jwt } from "better-auth/plugins";
import { scryptSync, randomBytes, timingSafeEqual } from "node:crypto";

export const auth = betterAuth({
  database: prismaAdapter(prisma, {
    provider: "postgresql",
  }),
  emailAndPassword: {
    enabled: true,
    password: {
      async hash(password) {
        const salt = randomBytes(16).toString("hex");
        const derivedKey = scryptSync(password, Buffer.from(salt, "hex"), 64, {
          N: 16384,
          r: 8,
          p: 1,
        });
        return `${salt}:${derivedKey.toString("hex")}`;
      },
      async verify({ hash, password }) {
        const [salt, key] = hash.split(":");
        if (!salt || !key) return false;

        const derivedKey = scryptSync(password, Buffer.from(salt, "hex"), 64, {
          N: 16384,
          r: 8,
          p: 1,
        });

        const actualKey = Buffer.from(key, "hex");
        return timingSafeEqual(derivedKey, actualKey);
      },
    },
  },
  user: {
    additionalFields: {
      role: {
        type: "string",
        enum: ["student", "teacher", "admin"],
        default: "student",
        returned: true,
      },
    },
  },
  experimental: { joins: true },
  plugins: [
    jwt({
      jwt: {
        definePayload: ({ user }) => {
          return {
            id: user.id,
            email: user.email,
            name: user.name,
            role: user.role,
          };
        },
        expirationTime: "6h",
      },
    }),
  ],
});
