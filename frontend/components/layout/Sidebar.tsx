"use client";

import {
  Grid2X2,
  GraduationCap,
  FileText,
  BookOpen,
  Clock3,
  Settings,
  Sparkles,
  X,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { cn } from "@/lib/utils";

const menuItems = [
  {
    label: "Home",
    icon: Grid2X2,
    href: "/",
  },
  {
    label: "My Classroom",
    icon: GraduationCap,
    href: "/classroom",
  },
  {
    label: "Assignments",
    icon: FileText,
    href: "/assignments",
  },
  {
    label: "Exams",
    icon: BookOpen,
    href: "/exams",
    active: true,
  },
  {
    label: "My Library",
    icon: Clock3,
    href: "/library",
  },
];

interface SidebarProps {
  open: boolean;
  onClose: () => void;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
}

export function Sidebar({ open, onClose, collapsed = false, onToggleCollapse }: SidebarProps) {
  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-40 flex-col border-r border-zinc-200 bg-white transition-all duration-300 lg:translate-x-0 lg:static lg:z-auto",
        open ? "translate-x-0" : "-translate-x-full",
        collapsed ? "w-20" : "w-[270px]"
      )}
    >
      {/* Mobile close button */}
      <div className="lg:hidden flex justify-end mb-4 pr-2">
        <button
          onClick={onClose}
          className="p-2 rounded-lg text-zinc-500 hover:bg-zinc-100"
          aria-label="Close sidebar"
        >
          <X size={20} />
        </button>
      </div>

      {/* Logo & Collapse Toggle */}
      <div className="flex items-center justify-between px-3 mb-8">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-zinc-900 font-bold text-white">
            V
          </div>
          {!collapsed && (
            <span className="text-xl font-semibold tracking-tight">
              VedaAI
            </span>
          )}
        </div>
        {onToggleCollapse && (
          <button
            onClick={onToggleCollapse}
            className="flex h-8 w-8 items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 transition-colors lg:hidden"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight size={20} /> : <ChevronLeft size={20} />}
          </button>
        )}
      </div>

      {/* AI Toolkit */}
      <button className={cn(
        "mb-8 flex h-11 items-center justify-center gap-2 rounded-full bg-zinc-900 text-sm font-medium text-white shadow-sm ring-2 ring-primary-300 transition-all duration-200",
        collapsed && "w-11 px-0"
      )}>
        <Sparkles size={15} />
        {!collapsed && <span>AI Teacher&apos;s Toolkit</span>}
      </button>

      {/* Navigation */}
      <nav className="mt-10 space-y-1 flex-1 overflow-y-auto px-2">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <a
              key={item.label}
              href={item.href}
              className={cn(
                "flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition",
                item.active
                  ? "bg-zinc-100 font-medium text-zinc-900"
                  : "text-zinc-500 hover:bg-zinc-50 hover:text-zinc-900",
                collapsed && "justify-center px-0"
              )}
              title={collapsed ? item.label : undefined}
            >
              <Icon size={16} className="flex-shrink-0" />
              {!collapsed && <span>{item.label}</span>}
            </a>
          );
        })}
      </nav>

      <div className={cn("mt-auto border-t border-zinc-200 pt-4 px-3", collapsed && "hidden")}>
        <button className="flex w-full items-center gap-3 px-4 py-3 text-sm text-zinc-500 hover:bg-zinc-50 rounded-lg transition">
          <Settings size={16} />
          <span>Settings</span>
        </button>

        <div className="mt-4 flex items-center gap-3 rounded-xl bg-zinc-50 p-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-green-50">
            🏫
          </div>

          <div>
            <p className="text-sm font-semibold text-zinc-900">
              Delhi Public School
            </p>
            <p className="text-xs text-zinc-500">
              Bokaro Steel City
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}