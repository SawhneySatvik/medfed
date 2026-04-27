import { Activity } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { RegisterForm } from "@/components/auth/register-form";

export default function RegisterPage() {
  return (
    <>
      {/* Mobile logo */}
      <div className="mb-8 flex items-center gap-3 lg:hidden">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary">
          <Activity className="h-5 w-5 text-white" />
        </div>
        <span className="font-heading text-lg font-bold">MedFlow HMS</span>
      </div>

      <Card className="border-0 shadow-none lg:border lg:shadow-sm">
        <CardHeader className="space-y-1 px-0 lg:px-6">
          <CardTitle className="font-heading text-2xl font-bold">
            Create an account
          </CardTitle>
          <CardDescription>
            Register to get started with MedFlow HMS
          </CardDescription>
        </CardHeader>
        <CardContent className="px-0 lg:px-6">
          <RegisterForm />
        </CardContent>
      </Card>
    </>
  );
}
