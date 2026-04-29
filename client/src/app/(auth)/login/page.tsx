import { Suspense } from "react";
import { Activity } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { LoginForm } from "@/components/auth/login-form";

export default function LoginPage() {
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
            Welcome back
          </CardTitle>
          <CardDescription>
            Sign in to your account to continue
          </CardDescription>
        </CardHeader>
        <CardContent className="px-0 lg:px-6">
          <Suspense>
            <LoginForm />
          </Suspense>
        </CardContent>
      </Card>

      {/* Demo credentials hint */}
      <div className="mt-6 rounded-lg border border-dashed border-border bg-muted/50 p-4">
        <p className="text-xs font-medium text-muted-foreground mb-2">
          Demo Credentials
        </p>
        <div className="grid gap-1 text-xs text-muted-foreground">
          <div className="flex justify-between">
            <span>Super Admin:</span>
            <code className="font-mono">superadmin@medflow.dev / superadmin123</code>
          </div>
          <div className="flex justify-between">
            <span>Admin:</span>
            <code className="font-mono">admin@medflow.dev / admin123</code>
          </div>
          <div className="flex justify-between">
            <span>Doctor:</span>
            <code className="font-mono">doctor@medflow.dev / doctor123</code>
          </div>
          <div className="flex justify-between">
            <span>Patient:</span>
            <code className="font-mono">patient@medflow.dev / patient123</code>
          </div>
        </div>
      </div>
    </>
  );
}
