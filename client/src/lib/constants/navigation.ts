import {
  LayoutDashboard,
  CalendarDays,
  Pill,
  FlaskConical,
  Receipt,
  UserCircle,
  Users,
  Clock,
  Stethoscope,
  UserCog,
  BedDouble,
  Building2,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

export const navigationByRole: Record<string, NavItem[]> = {
  super_admin: [
    { label: "Dashboard", href: "/superadmin", icon: LayoutDashboard },
    { label: "Hospitals", href: "/superadmin/hospitals", icon: Building2 },
  ],
  patient: [
    { label: "Dashboard", href: "/patient", icon: LayoutDashboard },
    { label: "Find Doctors", href: "/patient/doctors", icon: Stethoscope },
    { label: "Appointments", href: "/patient/appointments", icon: CalendarDays },
    { label: "Prescriptions", href: "/patient/prescriptions", icon: Pill },
    { label: "Lab Results", href: "/patient/labs", icon: FlaskConical },
    { label: "Billing", href: "/patient/billing", icon: Receipt },
    { label: "Profile", href: "/patient/profile", icon: UserCircle },
  ],
  doctor: [
    { label: "Dashboard", href: "/doctor", icon: LayoutDashboard },
    { label: "Appointments", href: "/doctor/appointments", icon: CalendarDays },
    { label: "Patients", href: "/doctor/patients", icon: Users },
    { label: "Schedule", href: "/doctor/schedule", icon: Clock },
    { label: "Profile", href: "/doctor/profile", icon: UserCircle },
  ],
  admin: [
    { label: "Dashboard", href: "/admin", icon: LayoutDashboard },
    { label: "Appointments", href: "/admin/appointments", icon: CalendarDays },
    { label: "Patients", href: "/admin/patients", icon: Users },
    { label: "Doctors", href: "/admin/doctors", icon: Stethoscope },
    { label: "Staff", href: "/admin/staff", icon: UserCog },
    { label: "Beds", href: "/admin/beds", icon: BedDouble },
    { label: "Billing", href: "/admin/billing", icon: Receipt },
    { label: "Labs", href: "/admin/labs", icon: FlaskConical },
  ],
};
