import { Activity } from "lucide-react";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Left: Branding panel */}
      <div className="hidden lg:flex lg:flex-col lg:justify-between bg-[hsl(var(--sidebar))] p-12 text-white">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
            <Activity className="h-6 w-6 text-white" />
          </div>
          <span className="font-heading text-xl font-bold tracking-tight">
            MedFlow HMS
          </span>
        </div>

        <div className="space-y-4">
          <blockquote className="text-lg font-medium leading-relaxed text-slate-300">
            &ldquo;Empowering hospitals with AI-driven care, while keeping
            patient data private through federated learning.&rdquo;
          </blockquote>
          <div className="text-sm text-slate-400">
            Multi-tenant Hospital Management System
          </div>
        </div>

        <div className="flex gap-6 text-xs text-slate-500">
          <span>Privacy-Preserving AI</span>
          <span>Federated Learning</span>
          <span>Multilingual Triage</span>
        </div>
      </div>

      {/* Right: Auth form */}
      <div className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-[400px]">{children}</div>
      </div>
    </div>
  );
}
