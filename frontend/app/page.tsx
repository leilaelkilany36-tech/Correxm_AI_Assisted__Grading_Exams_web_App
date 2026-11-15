import { SignInForm } from "@/components/sign-in-form";

export default function Page() {
  return (
    <div className="flex min-h-screen items-center justify-center p-4 bg-gradient-to-br from-background via-background to-muted/20">
      <div className="w-full max-w-md">
        <SignInForm />
      </div>
    </div>
  );
}
