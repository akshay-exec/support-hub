"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  Boxes,
  Inbox,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Menu,
  Moon,
  PlusCircle,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  Ticket,
  UserCircle,
  Users,
  X,
} from "lucide-react";

import { useApp } from "@/components/providers";

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
  badge?: number;
  badgeTone?: "blue" | "amber";
}

export function AppShell({
  role,
  children,
}: {
  role: "admin" | "customer";
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    user,
    loading,
    unreadNotifications,
    pendingCustomers,
    platform,
    theme,
    toggleTheme,
    logout,
  } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace("/login");
      return;
    }
    if (role === "admin" && user.role !== "admin") {
      router.replace("/portal");
      return;
    }
    if (role === "customer" && user.role === "admin") {
      router.replace("/admin");
    }
  }, [loading, user, role, router]);

  if (loading || !user || user.role !== role) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="glass-panel rounded-3xl px-8 py-6 flex items-center gap-3 text-sm font-medium">
          <div className="w-5 h-5 rounded-full border-2 border-blue-600 border-t-transparent animate-spin" />
          Loading {platform.platform_name}...
        </div>
      </div>
    );
  }

  const navItems: NavItem[] =
    role === "admin"
      ? [
          { href: "/admin", label: "Overview", icon: <LayoutDashboard className="w-4 h-4" /> },
          { href: "/admin/analytics", label: "Analytics", icon: <BarChart3 className="w-4 h-4" /> },
          { href: "/admin/tickets", label: "All Tickets", icon: <Inbox className="w-4 h-4" /> },
          { href: "/admin/applications", label: "Applications", icon: <Boxes className="w-4 h-4" /> },
          {
            href: "/admin/customers",
            label: "Customers",
            icon: <Users className="w-4 h-4" />,
            badge: pendingCustomers,
            badgeTone: "amber",
          },
          {
            href: "/admin/notifications",
            label: "Notifications",
            icon: <Bell className="w-4 h-4" />,
            badge: unreadNotifications,
            badgeTone: "blue",
          },
          { href: "/admin/settings", label: "Settings", icon: <Settings className="w-4 h-4" /> },
          { href: "/admin/profile", label: "Profile", icon: <UserCircle className="w-4 h-4" /> },
        ]
      : [
          { href: "/portal", label: "Dashboard", icon: <LayoutDashboard className="w-4 h-4" /> },
          { href: "/portal/tickets/new", label: "Submit Ticket", icon: <PlusCircle className="w-4 h-4" /> },
          { href: "/portal/tickets", label: "My Tickets", icon: <Ticket className="w-4 h-4" /> },
          { href: "/portal/applications", label: "Applications", icon: <Boxes className="w-4 h-4" /> },
          {
            href: "/portal/notifications",
            label: "Notifications",
            icon: <Bell className="w-4 h-4" />,
            badge: unreadNotifications,
            badgeTone: "blue",
          },
          { href: "/portal/profile", label: "Profile", icon: <UserCircle className="w-4 h-4" /> },
        ];

  const isActive = (href: string) => {
    if (href === "/admin" || href === "/portal") return pathname === href;
    if (href === "/portal/tickets") {
      return pathname === "/portal/tickets" || (pathname.startsWith("/portal/tickets/") && pathname !== "/portal/tickets/new");
    }
    return pathname.startsWith(href);
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const target = role === "admin" ? "/admin/tickets" : "/portal/tickets";
    const trimmed = searchQuery.trim();
    router.push(trimmed ? `${target}?q=${encodeURIComponent(trimmed)}` : target);
  };

  const handleLogout = async () => {
    await logout();
    router.replace("/login");
  };

  const initials = `${(user.first_name || user.email).slice(0, 1)}${(user.last_name || "").slice(0, 1)}`.toUpperCase();

  const SidebarContent = (
    <div className="flex flex-col h-full">
      <div className="px-5 py-5 flex items-center justify-between border-b border-white/40 dark:border-white/10">
        <Link
          href={role === "admin" ? "/admin" : "/portal"}
          className="flex items-center gap-2.5 font-bold text-base tracking-tight"
        >
          <span className="w-8 h-8 rounded-xl bg-blue-600/90 text-white flex items-center justify-center shadow-md shadow-blue-600/25">
            {role === "admin" ? (
              <ShieldCheck className="w-4 h-4" />
            ) : (
              <LifeBuoy className="w-4 h-4" />
            )}
          </span>
          <span>{platform.platform_name}</span>
        </Link>
        {role === "admin" && (
          <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-blue-600/15 text-blue-700 dark:text-blue-300 border border-blue-500/25">
            Admin
          </span>
        )}
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center justify-between px-3.5 py-2.5 rounded-full text-sm font-medium transition-all ${
                active
                  ? "bg-blue-600/90 text-white shadow-md shadow-blue-600/20"
                  : "text-slate-700 dark:text-slate-300 hover:bg-white/60 dark:hover:bg-white/10"
              }`}
            >
              <span className="flex items-center gap-3">
                {item.icon}
                <span>{item.label}</span>
              </span>
              {item.badge && item.badge > 0 ? (
                <span
                  className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
                    active
                      ? "bg-white/25 text-white"
                      : item.badgeTone === "amber"
                      ? "bg-amber-500/20 text-amber-800 dark:text-amber-300"
                      : "bg-blue-600/15 text-blue-700 dark:text-blue-300"
                  }`}
                >
                  {item.badge}
                </span>
              ) : null}
            </Link>
          );
        })}
      </nav>

      <div className="p-3 border-t border-white/40 dark:border-white/10">
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-full text-sm font-medium glass-subtle hover:bg-white/75 dark:hover:bg-white/15 transition-colors cursor-pointer"
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      {/* Desktop Frosted Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 glass-sidebar sticky top-0 h-screen">
        {SidebarContent}
      </aside>

      {/* Mobile Glass Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-950/35 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full glass-panel rounded-r-3xl">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute top-4 right-4 p-1.5 rounded-full glass-subtle"
              aria-label="Close menu"
            >
              <X className="w-4 h-4" />
            </button>
            {SidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="glass-topbar sticky top-0 z-30 h-16 px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 flex-1">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-full glass-subtle"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <form
              onSubmit={handleSearch}
              className="hidden sm:flex items-center gap-2 glass-input rounded-full px-3.5 py-1.5 w-full max-w-sm"
            >
              <Search className="w-4 h-4 text-slate-400 shrink-0" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={
                  role === "admin"
                    ? "Search tickets, customers, or #..."
                    : "Search your tickets by # or subject..."
                }
                className="bg-transparent border-0 outline-none text-sm w-full placeholder:text-slate-400"
              />
            </form>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-full glass-subtle hover:bg-white/75 dark:hover:bg-white/15 transition-colors cursor-pointer"
              title={theme === "light" ? "Switch to dark glass" : "Switch to light glass"}
              aria-label="Toggle theme"
            >
              {theme === "light" ? (
                <Moon className="w-4 h-4 text-slate-700" />
              ) : (
                <Sun className="w-4 h-4 text-amber-300" />
              )}
            </button>

            <Link
              href={role === "admin" ? "/admin/notifications" : "/portal/notifications"}
              className="relative p-2 rounded-full glass-subtle hover:bg-white/75 dark:hover:bg-white/15 transition-colors"
              title="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadNotifications > 0 && (
                <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-blue-600 text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadNotifications}
                </span>
              )}
            </Link>

            <Link
              href={role === "admin" ? "/admin/profile" : "/portal/profile"}
              className="flex items-center gap-2 pl-1.5 pr-3 py-1 rounded-full glass-subtle hover:bg-white/75 dark:hover:bg-white/15 transition-colors"
            >
              {user.avatar ? (
                <img
                  src={user.avatar}
                  alt={user.display_name}
                  className="w-7 h-7 rounded-full object-cover"
                />
              ) : (
                <span className="w-7 h-7 rounded-full bg-blue-600/20 text-blue-700 dark:text-blue-300 text-xs font-bold flex items-center justify-center">
                  {initials}
                </span>
              )}
              <span className="hidden md:inline text-sm font-medium truncate max-w-[140px]">
                {user.display_name}
              </span>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-7 w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
