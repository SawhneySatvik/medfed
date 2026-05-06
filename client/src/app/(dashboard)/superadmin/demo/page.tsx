import Link from "next/link";
import { Activity, ArrowRight, Sparkles } from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const DEMOS = [
  {
    href: "/superadmin/demo/diabetes",
    title: "Pima Indians Diabetes",
    blurb:
      "Federated learning on the classic 768-row binary classification benchmark. Three simulated hospitals, FedAvg vs FedProx, live convergence chart, comparison against a centralised upper bound.",
    badge: "Live demo",
    accent: "from-teal-500 to-teal-700",
    icon: Activity,
  },
];

export default function DemoLanding() {
  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-teal-700">
          <Sparkles className="h-3 w-3" />
          Federated Learning Demos
        </p>
        <h1 className="font-heading text-2xl font-semibold tracking-tight">
          Curated showcases for presentations
        </h1>
        <p className="max-w-2xl text-sm text-muted-foreground">
          Self-contained demos with public datasets, designed to walk an
          academic audience through the privacy-vs-accuracy tradeoff. Each
          demo runs in-process; nothing here touches real patient data.
        </p>
      </header>

      <div className="grid gap-4 sm:grid-cols-2">
        {DEMOS.map((d) => {
          const Icon = d.icon;
          return (
            <Link
              key={d.href}
              href={d.href}
              className="group rounded-2xl outline-none ring-offset-2 ring-offset-background focus-visible:ring-2 focus-visible:ring-teal-500"
            >
              <Card className="h-full transition-all group-hover:-translate-y-px group-hover:border-teal-200 group-hover:shadow-md">
                <CardHeader>
                  <div className="flex items-start justify-between gap-3">
                    <span
                      className={`flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br ${d.accent} text-white shadow-sm ring-1 ring-inset ring-white/15`}
                    >
                      <Icon className="h-5 w-5" />
                    </span>
                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-800">
                      {d.badge}
                    </span>
                  </div>
                  <CardTitle className="pt-3 font-heading text-lg">
                    {d.title}
                  </CardTitle>
                  <CardDescription className="text-sm leading-relaxed">
                    {d.blurb}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-teal-700 transition-all group-hover:gap-2">
                    Open demo
                    <ArrowRight className="h-3.5 w-3.5" />
                  </span>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
