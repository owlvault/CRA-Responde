import { useState } from "react";
import { Outlet, NavLink, useNavigate } from "react-router-dom";
import { cn } from "@/lib/utils";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Badge } from "@/components/ui/badge";
import { NotificationsPopover } from "@/components/NotificationsPopover";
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
  Users,
  LogOut,
  User,
  Shield,
  UserCheck,
  BarChart3,
  GitCompare,
} from "lucide-react";

export const Layout = () => {
  const [collapsed, setCollapsed] = useState(false);
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();

  // Navigation items - some are admin-only, some are for everyone
  const navigation = [
    { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard, adminOnly: false },
    { name: "Ingesta de Datos", href: "/ingesta", icon: Upload, adminOnly: true },
    { name: "Iteraciones", href: "/iteraciones", icon: RefreshCw, adminOnly: false },
    { name: "Mi Rendimiento", href: "/metricas", icon: BarChart3, adminOnly: false },
    { name: "Humano vs IA", href: "/comparacion", icon: GitCompare, adminOnly: true },
    { name: "Base de Conocimiento", href: "/conocimiento", icon: BookOpen, adminOnly: true },
    { name: "Resultados", href: "/resultados", icon: FileText, adminOnly: true },
    { name: "Configuración", href: "/configuracion", icon: Settings, adminOnly: true },
    { name: "Usuarios", href: "/usuarios", icon: Users, adminOnly: true },
  ];

  // Filter navigation based on user role
  const filteredNavigation = navigation.filter(
    (item) => !item.adminOnly || isAdmin
  );

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const getInitials = (name) => {
    if (!name) return "U";
    return name
      .split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  };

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
              {filteredNavigation.map((item) => (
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

          {/* User Info & Logout */}
          <div className="border-t border-primary-foreground/10 p-3">
            {collapsed ? (
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="w-full text-primary-foreground hover:bg-primary-foreground/10"
                    data-testid="user-menu-collapsed"
                  >
                    <Avatar className="h-8 w-8">
                      <AvatarFallback className="bg-primary-foreground/20 text-primary-foreground text-xs">
                        {getInitials(user?.name)}
                      </AvatarFallback>
                    </Avatar>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent side="right" align="end" className="w-56">
                  <DropdownMenuLabel>
                    <div className="flex flex-col">
                      <span>{user?.name}</span>
                      <span className="text-xs text-muted-foreground">{user?.email}</span>
                    </div>
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={handleLogout} className="text-destructive">
                    <LogOut className="h-4 w-4 mr-2" />
                    Cerrar Sesión
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center gap-3 px-2">
                  <Avatar className="h-9 w-9">
                    <AvatarFallback className="bg-primary-foreground/20 text-primary-foreground text-sm">
                      {getInitials(user?.name)}
                    </AvatarFallback>
                  </Avatar>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-primary-foreground truncate">
                      {user?.name}
                    </p>
                    <div className="flex items-center gap-1">
                      {isAdmin ? (
                        <Badge variant="secondary" className="text-[10px] px-1.5 py-0 h-4 bg-primary-foreground/20 text-primary-foreground border-0">
                          <Shield className="h-2.5 w-2.5 mr-0.5" />
                          Admin
                        </Badge>
                      ) : (
                        <Badge variant="secondary" className="text-[10px] px-1.5 py-0 h-4 bg-primary-foreground/20 text-primary-foreground border-0">
                          <UserCheck className="h-2.5 w-2.5 mr-0.5" />
                          Validador
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleLogout}
                  className="w-full justify-start text-primary-foreground/70 hover:bg-primary-foreground/10 hover:text-primary-foreground"
                  data-testid="logout-btn"
                >
                  <LogOut className="h-4 w-4 mr-2" />
                  Cerrar Sesión
                </Button>
              </div>
            )}
          </div>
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
        <header className="glass-header sticky top-0 z-30 h-16 flex items-center justify-between px-6">
          <div className="flex-1" />
          {/* Notifications and User badge in header */}
          <div className="flex items-center gap-3">
            <NotificationsPopover />
            {isAdmin ? (
              <Badge variant="outline" className="text-xs">
                <Shield className="h-3 w-3 mr-1" />
                Administrador
              </Badge>
            ) : (
              <Badge variant="outline" className="text-xs">
                <UserCheck className="h-3 w-3 mr-1" />
                Validador
              </Badge>
            )}
          </div>
        </header>

        {/* Page Content */}
        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
};
