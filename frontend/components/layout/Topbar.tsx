"use client";

import { Menu, Bell, User, LogOut, ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger, DropdownMenuSeparator } from "@/components/ui/dropdown-menu";

interface TopbarProps {
  onMenuClick: () => void;
  sidebarOpen: boolean;
  sidebarCollapsed: boolean;
  onToggleSidebarCollapse: () => void;
}

export function Topbar({ onMenuClick, sidebarOpen, sidebarCollapsed, onToggleSidebarCollapse }: TopbarProps) {
  return (
    <header className="sticky top-0 z-30 h-14 border-b border-zinc-200 bg-white/80 backdrop-blur-sm">
      <div className="flex h-full items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={onMenuClick}
            className="lg:hidden"
            aria-label={sidebarOpen ? "Close sidebar" : "Open sidebar"}
          >
            <Menu size={20} />
          </Button>
          
          <Button
            variant="ghost"
            size="icon"
            onClick={onToggleSidebarCollapse}
            className="hidden lg:flex"
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? <ChevronRight size={20} /> : <ChevronLeft size={20} />}
          </Button>
           
          <div className="hidden sm:flex items-center gap-2 border border-zinc-200 rounded-xl px-4 py-2 bg-zinc-50">
            <span className="text-sm text-zinc-500">Exams</span>
            <span className="text-sm font-medium text-zinc-900">/</span>
            <span className="text-sm font-medium text-primary-600">Assessment View</span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" className="h-10 w-10 relative">
            <Bell size={20} />
            <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-red-500" />
          </Button>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" className="h-10 w-10 rounded-full gap-1">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-100 text-primary-600 font-medium text-sm">
                  MR
                </div>
                <ChevronDown size={14} />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48">
              <div className="px-2 py-1.5 border-b border-zinc-200">
                <p className="text-sm font-medium text-zinc-900">Madhur Rastogi</p>
                <p className="text-xs text-zinc-500">teacher@dpsbokaro.edu.in</p>
              </div>
              <DropdownMenuSeparator />
              <DropdownMenuItem className="flex items-center gap-2">
                <User size={14} />
                Profile
              </DropdownMenuItem>
              <DropdownMenuItem className="flex items-center gap-2">
                <LogOut size={14} />
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  );
}