import { useState, useEffect } from "react";
import { getStats, startIteration, processAll } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import {
  FileText,
  RefreshCw,
  DollarSign,
  CheckCircle2,
  Clock,
  AlertCircle,
  TrendingUp,
  Database,
  Play,
  Zap,
} from "lucide-react";

const statusConfig = {
  idle: { label: "Inactivo", color: "bg-slate-100 text-slate-700", icon: Clock },
  ready: { label: "Listo", color: "bg-blue-100 text-blue-700", icon: CheckCircle2 },
  processing: { label: "Procesando", color: "bg-amber-100 text-amber-700", icon: RefreshCw },
  awaiting_feedback: { label: "Esperando Retroalimentación", color: "bg-purple-100 text-purple-700", icon: AlertCircle },
  ready_for_production: { label: "Listo para Producción", color: "bg-teal-100 text-teal-700", icon: Zap },
  completed: { label: "Completado", color: "bg-green-100 text-green-700", icon: CheckCircle2 },
  aborted: { label: "Abortado", color: "bg-red-100 text-red-700", icon: AlertCircle },
};

export const DashboardPage = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  const fetchStats = async () => {
    try {
      const response = await getStats();
      setStats(response.data);
    } catch (error) {
      console.error("Error fetching stats:", error);
      toast.error("Error al cargar estadísticas");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleStartIteration = async () => {
    setActionLoading(true);
    try {
      const response = await startIteration();
      toast.success(`Iteración ${response.data.iteration_number} iniciada`);
      fetchStats();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Error al iniciar iteración");
    } finally {
      setActionLoading(false);
    }
  };

  const handleProcessAll = async () => {
    setActionLoading(true);
    try {
      const response = await processAll();
      toast.success(`${response.data.processed} peticiones procesadas`);
      fetchStats();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Error al procesar");
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const status = statusConfig[stats?.status] || statusConfig.idle;
  const StatusIcon = status.icon;
  const progressPercent = stats?.total_petitions > 0 
    ? Math.round((stats.processed_petitions / stats.total_petitions) * 100) 
    : 0;

  return (
    <div className="space-y-6" data-testid="dashboard-page">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground">
            Panel de Control
          </h1>
          <p className="text-muted-foreground mt-1">
            Sistema Inteligente de Respuesta a Peticiones Ciudadanas
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Badge className={status.color} data-testid="status-badge">
            <StatusIcon className="h-3.5 w-3.5 mr-1.5" />
            {status.label}
          </Badge>
          <Button
            onClick={handleStartIteration}
            disabled={actionLoading || !['ready', 'awaiting_feedback', 'idle'].includes(stats?.status)}
            data-testid="start-iteration-btn"
          >
            <Play className="h-4 w-4 mr-2" />
            Nueva Iteración
          </Button>
          {stats?.status === 'ready_for_production' && (
            <Button
              onClick={handleProcessAll}
              disabled={actionLoading}
              variant="default"
              className="bg-teal-600 hover:bg-teal-700"
              data-testid="process-all-btn"
            >
              <Zap className="h-4 w-4 mr-2" />
              Procesar Todo
            </Button>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Progress Card */}
        <Card className="card-hover" data-testid="progress-card">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <FileText className="h-4 w-4" />
              Progreso Total
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between mb-2">
              <span className="text-2xl font-bold tabular-nums">{progressPercent}%</span>
              <span className="text-sm text-muted-foreground">
                {stats?.processed_petitions || 0} / {stats?.total_petitions || 0}
              </span>
            </div>
            <Progress value={progressPercent} className="h-2" />
          </CardContent>
        </Card>

        {/* Iteration Card */}
        <Card className="card-hover" data-testid="iteration-card">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <RefreshCw className="h-4 w-4" />
              Iteración Actual
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-baseline gap-2">
              <span className="text-3xl font-bold tabular-nums">
                {stats?.current_iteration || 0}
              </span>
              <span className="text-muted-foreground">/ 5</span>
            </div>
            <p className="text-sm text-muted-foreground mt-1">
              Calidad promedio: {(stats?.avg_quality || 0).toFixed(1)}/5
            </p>
          </CardContent>
        </Card>

        {/* Cost Card */}
        <Card className="card-hover" data-testid="cost-card">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <DollarSign className="h-4 w-4" />
              Costo Acumulado
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-bold tabular-nums">
                ${(stats?.total_cost_real || 0).toFixed(4)}
              </span>
              <span className="text-sm text-muted-foreground">USD</span>
            </div>
            <p className="text-sm text-muted-foreground mt-1">
              Estimado: ${(stats?.total_cost_estimated || 0).toFixed(4)}
            </p>
          </CardContent>
        </Card>

        {/* Data Card */}
        <Card className="card-hover" data-testid="data-card">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <Database className="h-4 w-4" />
              Datos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-1">
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">Únicas:</span>
                <span className="font-medium tabular-nums">{stats?.unique_petitions || 0}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-sm text-muted-foreground">En caché:</span>
                <span className="font-medium tabular-nums text-teal-600">{stats?.cached_responses || 0}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Quality Chart */}
        <Card data-testid="quality-chart-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-teal-600" />
              Calidad por Iteración
            </CardTitle>
            <CardDescription>
              Promedio de calificación humana (0-5)
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={stats?.quality_by_iteration || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis 
                    dataKey="iteration" 
                    stroke="hsl(var(--muted-foreground))"
                    fontSize={12}
                    tickLine={false}
                  />
                  <YAxis 
                    domain={[0, 5]} 
                    stroke="hsl(var(--muted-foreground))"
                    fontSize={12}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--card))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '6px',
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="quality"
                    stroke="#0d9488"
                    strokeWidth={2}
                    dot={{ fill: '#0d9488', strokeWidth: 2 }}
                    name="Calidad"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Cost Chart */}
        <Card data-testid="cost-chart-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-amber-600" />
              Costos por Iteración
            </CardTitle>
            <CardDescription>
              Comparativa estimado vs. real (USD)
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats?.cost_by_iteration || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis 
                    dataKey="iteration" 
                    stroke="hsl(var(--muted-foreground))"
                    fontSize={12}
                    tickLine={false}
                  />
                  <YAxis 
                    stroke="hsl(var(--muted-foreground))"
                    fontSize={12}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--card))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '6px',
                    }}
                  />
                  <Legend />
                  <Bar dataKey="estimated" fill="#64748b" name="Estimado" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="real" fill="#0d9488" name="Real" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Iterations */}
      {stats?.iterations && stats.iterations.length > 0 && (
        <Card data-testid="iterations-table-card">
          <CardHeader>
            <CardTitle>Historial de Iteraciones</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-4 font-medium text-muted-foreground">Iteración</th>
                    <th className="text-left py-3 px-4 font-medium text-muted-foreground">Estado</th>
                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Preguntas</th>
                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Calidad</th>
                    <th className="text-right py-3 px-4 font-medium text-muted-foreground">Costo</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.iterations.map((iteration) => (
                    <tr key={iteration.id} className="border-b border-border/50 hover:bg-muted/50">
                      <td className="py-3 px-4 font-medium">#{iteration.iteration_number}</td>
                      <td className="py-3 px-4">
                        <Badge variant="outline" className="capitalize">
                          {iteration.status === 'awaiting_feedback' ? 'Esperando' : iteration.status}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 text-right tabular-nums">{iteration.processed_questions}</td>
                      <td className="py-3 px-4 text-right tabular-nums">
                        <span className={iteration.avg_quality >= 4 ? 'text-teal-600' : iteration.avg_quality >= 3 ? 'text-amber-600' : 'text-red-600'}>
                          {iteration.avg_quality.toFixed(1)}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right tabular-nums">${iteration.total_cost.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
