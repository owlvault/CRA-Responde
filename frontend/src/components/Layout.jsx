import { useState } from "react";
import { Outlet, NavLink } from "react-router-dom";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  LayoutDashboard,
  Upload,
  RefreshCw,
  BookOpen,
  Settings,
  FileText,
  Menu,
  ChevronLeft,
  Scale,
} from "lucide-react";

const navigation = [
  { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { name: "Ingesta de Datos", href: "/ingesta", icon: Upload },
  { name: "Iteraciones", href: "/iteraciones", icon: RefreshCw },
  { name: "Base de Conocimiento", href: "/conocimiento", icon: BookOpen },
  { name: "Resultados", href: "/resultados", icon: FileText },
  { name: "Configuración", href: "/configuracion", icon: Settings },
];

export const Layout = () => {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="min-h-screen bg-background">
      {/* Sidebar */}
      <aside
        className={cn(
          "fixed left-0 top-0 z-40 h-screen bg-primary transition-all duration-300",
          collapsed ? "w-16" : "w-64"
        )}
        data-testid="sidebar"
      >
        <div className="flex h-full flex-col">
          {/* Logo */}
          <div className="flex h-16 items-center justify-between px-4 border-b border-primary-foreground/10">
            {!collapsed && (
              <div className="flex items-center gap-2">
                <Scale className="h-6 w-6 text-primary-foreground" />
                <span className="font-heading font-bold text-lg text-primary-foreground">
                  SIRP-Aseo
                </span>
              </div>
            )}
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setCollapsed(!collapsed)}
              className="text-primary-foreground hover:bg-primary-foreground/10"
              data-testid="sidebar-toggle"
            >
              {collapsed ? (
                <Menu className="h-5 w-5" />
              ) : (
                <ChevronLeft className="h-5 w-5" />
              )}
            </Button>
          </div>

          {/* Navigation */}
          <ScrollArea className="flex-1 py-4">
            <nav className="space-y-1 px-2">
              {navigation.map((item) => (
                <NavLink
                  key={item.name}
                  to={item.href}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-primary-foreground/20 text-primary-foreground"
                        : "text-primary-foreground/70 hover:bg-primary-foreground/10 hover:text-primary-foreground"
                    )
                  }
                  data-testid={`nav-${item.name.toLowerCase().replace(/\s+/g, '-')}`}
                >
                  <item.icon className="h-5 w-5 flex-shrink-0" />
                  {!collapsed && <span>{item.name}</span>}
                </NavLink>
              ))}
            </nav>
          </ScrollArea>

          {/* Footer */}
          {!collapsed && (
            <div className="border-t border-primary-foreground/10 p-4">
              <p className="text-xs text-primary-foreground/50 text-center">
                Sistema Inteligente de Respuesta a Peticiones
              </p>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <main
        className={cn(
          "min-h-screen transition-all duration-300",
          collapsed ? "ml-16" : "ml-64"
        )}
      >
        {/* Header */}
        <header className="glass-header sticky top-0 z-30 h-16 flex items-center px-6">
          <div className="flex-1" />
        </header>

        {/* Page Content */}
        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
};
