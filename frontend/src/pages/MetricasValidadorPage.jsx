import { useState, useEffect } from "react";
import { useAuth } from "@/context/AuthContext";
import { getAllValidatorsMetrics, getMyPerformanceMetrics, getExportMetricsExcelUrl } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import {
  Trophy,
  Target,
  TrendingUp,
  Users,
  CheckCircle2,
  Award,
  Activity,
  Loader2,
  Star,
  BarChart3,
  Download,
} from "lucide-react";

const COLORS = ['#ef4444', '#f97316', '#eab308', '#22c55e'];

export const MetricasValidadorPage = () => {
  const { isAdmin, user } = useAuth();
  const [myMetrics, setMyMetrics] = useState(null);
  const [allMetrics, setAllMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      setLoading(true);
      try {
        // Always get personal metrics
        const myResponse = await getMyPerformanceMetrics();
        setMyMetrics(myResponse.data);

        // If admin, also get all validators metrics
        if (isAdmin) {
          const allResponse = await getAllValidatorsMetrics();
          setAllMetrics(allResponse.data);
        }
      } catch (err) {
        setError("Error al cargar métricas");
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchMetrics();
  }, [isAdmin]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        <p>{error}</p>
      </div>
    );
  }

  const scoreDistributionData = myMetrics?.score_distribution
    ? Object.entries(myMetrics.score_distribution).map(([range, count]) => ({
        name: range,
        value: count,
      }))
    : [];

  const getProductivityColor = (score) => {
    if (score >= 70) return "text-green-600";
    if (score >= 50) return "text-amber-600";
    return "text-red-600";
  };

  const getPercentileLabel = (percentile) => {
    if (percentile >= 90) return "Excelente";
    if (percentile >= 70) return "Por encima del promedio";
    if (percentile >= 50) return "Promedio";
    if (percentile >= 30) return "Por debajo del promedio";
    return "Necesita mejorar";
  };

  const handleExportExcel = () => {
    const token = localStorage.getItem('sabia_token');
    const url = getExportMetricsExcelUrl();
    // Open in new window with auth header via fetch
    fetch(url, {
      headers: { Authorization: `Bearer ${token}` }
    })
      .then(res => res.blob())
      .then(blob => {
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = `metricas_sirp_${new Date().toISOString().split('T')[0]}.xlsx`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(downloadUrl);
      })
      .catch(err => console.error('Export error:', err));
  };

  return (
    <div className="space-y-6" data-testid="metricas-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground flex items-center gap-2">
            <BarChart3 className="h-6 w-6" />
            {isAdmin ? "Métricas de Validadores" : "Mi Rendimiento"}
          </h1>
          <p className="text-muted-foreground mt-1">
            {isAdmin
              ? "Monitorea el rendimiento de todos los validadores"
              : "Visualiza tu progreso y métricas de validación"}
          </p>
        </div>
        {isAdmin && (
          <Button onClick={handleExportExcel} variant="outline" data-testid="export-excel-btn">
            <Download className="h-4 w-4 mr-2" />
            Exportar Excel
          </Button>
        )}
      </div>

      {isAdmin ? (
        <Tabs defaultValue="overview" className="space-y-4">
          <TabsList>
            <TabsTrigger value="overview">Vista General</TabsTrigger>
            <TabsTrigger value="details">Detalle por Validador</TabsTrigger>
            <TabsTrigger value="my-stats">Mis Estadísticas</TabsTrigger>
          </TabsList>

          <TabsContent value="overview">
            <AdminOverview allMetrics={allMetrics} />
          </TabsContent>

          <TabsContent value="details">
            <ValidatorDetailsTable validators={allMetrics?.validators || []} />
          </TabsContent>

          <TabsContent value="my-stats">
            <PersonalMetrics metrics={myMetrics} />
          </TabsContent>
        </Tabs>
      ) : (
        <PersonalMetrics metrics={myMetrics} />
      )}
    </div>
  );
};

// Admin Overview Component
const AdminOverview = ({ allMetrics }) => {
  if (!allMetrics) return null;

  const topValidators = allMetrics.validators.slice(0, 5);

  return (
    <div className="space-y-6">
      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <Users className="h-4 w-4" />
              Total Validadores
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{allMetrics.total_validators}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4" />
              Total Validaciones
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{allMetrics.summary.total_validations}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <Star className="h-4 w-4" />
              Calidad Promedio
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{allMetrics.summary.avg_quality}/5</p>
          </CardContent>
        </Card>
      </div>

      {/* Top Validators */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Trophy className="h-5 w-5 text-amber-500" />
            Top Validadores
          </CardTitle>
          <CardDescription>Ordenados por puntuación de productividad</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {topValidators.map((v, index) => (
              <div key={v.validator_id} className="flex items-center gap-4">
                <div className="flex items-center justify-center w-8 h-8 rounded-full bg-primary/10 text-primary font-bold">
                  {index + 1}
                </div>
                <div className="flex-1">
                  <p className="font-medium">{v.validator_name}</p>
                  <p className="text-sm text-muted-foreground">
                    {v.total_validated} validaciones • {v.approval_rate}% aprobación
                  </p>
                </div>
                <div className="text-right">
                  <p className={`text-lg font-bold ${getProductivityColor(v.productivity_score)}`}>
                    {v.productivity_score}
                  </p>
                  <p className="text-xs text-muted-foreground">Productividad</p>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Productivity Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Productividad por Validador</CardTitle>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={allMetrics.validators}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="validator_name" tick={{ fontSize: 12 }} />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Bar dataKey="productivity_score" fill="#3b82f6" name="Productividad" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
};

// Validator Details Table
const ValidatorDetailsTable = ({ validators }) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Detalle de Validadores</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Validador</TableHead>
              <TableHead>Estado</TableHead>
              <TableHead className="text-center">Validaciones</TableHead>
              <TableHead className="text-center">Calif. Promedio</TableHead>
              <TableHead className="text-center">% Aprobación</TableHead>
              <TableHead className="text-center">Productividad</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {validators.map((v) => (
              <TableRow key={v.validator_id}>
                <TableCell>
                  <div>
                    <p className="font-medium">{v.validator_name}</p>
                    <p className="text-xs text-muted-foreground">{v.validator_email}</p>
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant={v.is_active ? "default" : "secondary"}>
                    {v.is_active ? "Activo" : "Inactivo"}
                  </Badge>
                </TableCell>
                <TableCell className="text-center font-medium">{v.total_validated}</TableCell>
                <TableCell className="text-center">
                  <span className={v.avg_score_given >= 4 ? "text-green-600" : v.avg_score_given >= 3 ? "text-amber-600" : "text-red-600"}>
                    {v.avg_score_given}/5
                  </span>
                </TableCell>
                <TableCell className="text-center">{v.approval_rate}%</TableCell>
                <TableCell className="text-center">
                  <div className="flex items-center justify-center gap-2">
                    <Progress value={v.productivity_score} className="w-16 h-2" />
                    <span className="text-sm font-medium">{v.productivity_score}</span>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
};

// Personal Metrics Component
const PersonalMetrics = ({ metrics }) => {
  if (!metrics) return null;

  const scoreDistData = Object.entries(metrics.score_distribution).map(([range, count], index) => ({
    name: range,
    value: count,
    color: COLORS[index],
  }));

  const getProductivityColor = (score) => {
    if (score >= 70) return "text-green-600";
    if (score >= 50) return "text-amber-600";
    return "text-red-600";
  };

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4" />
              Peticiones Validadas
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{metrics.total_validated}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <Star className="h-4 w-4" />
              Calificación Promedio
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{metrics.avg_score_given}/5</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <Target className="h-4 w-4" />
              Tasa de Aprobación
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{metrics.approval_rate}%</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
              <Trophy className="h-4 w-4" />
              Productividad
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className={`text-3xl font-bold ${getProductivityColor(metrics.productivity_score)}`}>
              {metrics.productivity_score}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Comparison with Team (if available) */}
      {metrics.comparison && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-5 w-5" />
              Comparación con el Equipo
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-2">
                <p className="text-sm text-muted-foreground">Validaciones</p>
                <div className="flex items-end gap-2">
                  <span className="text-2xl font-bold">{metrics.comparison.your_validated}</span>
                  <span className="text-sm text-muted-foreground mb-1">
                    vs {metrics.comparison.avg_validated} promedio
                  </span>
                </div>
                <Progress
                  value={(metrics.comparison.your_validated / Math.max(metrics.comparison.avg_validated * 2, 1)) * 100}
                  className="h-2"
                />
              </div>

              <div className="space-y-2">
                <p className="text-sm text-muted-foreground">Calificación Promedio</p>
                <div className="flex items-end gap-2">
                  <span className="text-2xl font-bold">{metrics.comparison.your_avg_score}</span>
                  <span className="text-sm text-muted-foreground mb-1">
                    vs {metrics.comparison.team_avg_score} equipo
                  </span>
                </div>
                <Progress value={(metrics.comparison.your_avg_score / 5) * 100} className="h-2" />
              </div>

              <div className="space-y-2">
                <p className="text-sm text-muted-foreground">Percentil</p>
                <div className="flex items-center gap-2">
                  <span className="text-2xl font-bold">{metrics.comparison.percentile}%</span>
                  <Badge variant="outline">
                    {metrics.comparison.percentile >= 70 ? "Top performer" : ""}
                  </Badge>
                </div>
                <Progress value={metrics.comparison.percentile} className="h-2" />
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Score Distribution */}
        <Card>
          <CardHeader>
            <CardTitle>Distribución de Calificaciones</CardTitle>
            <CardDescription>Calificaciones que has otorgado</CardDescription>
          </CardHeader>
          <CardContent>
            {metrics.total_validated > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={scoreDistData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={90}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, value }) => `${name}: ${value}`}
                  >
                    {scoreDistData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[250px] text-muted-foreground">
                Sin datos de calificaciones
              </div>
            )}
          </CardContent>
        </Card>

        {/* Quality Trend */}
        <Card>
          <CardHeader>
            <CardTitle>Tendencia de Calidad</CardTitle>
            <CardDescription>Calificación promedio por iteración</CardDescription>
          </CardHeader>
          <CardContent>
            {metrics.quality_trend?.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <LineChart data={metrics.quality_trend}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="iteration" label={{ value: 'Iteración', position: 'bottom' }} />
                  <YAxis domain={[0, 5]} />
                  <Tooltip
                    formatter={(value, name) => [value, name === 'avg_score' ? 'Calif. Promedio' : name]}
                    labelFormatter={(label) => `Iteración ${label}`}
                  />
                  <Line
                    type="monotone"
                    dataKey="avg_score"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    dot={{ fill: '#3b82f6' }}
                    name="Calif. Promedio"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[250px] text-muted-foreground">
                Sin datos de tendencia
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Validations by Iteration */}
      {Object.keys(metrics.validated_by_iteration || {}).length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Validaciones por Iteración</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart
                data={Object.entries(metrics.validated_by_iteration).map(([iter, count]) => ({
                  iteration: `Iter ${iter}`,
                  validaciones: count,
                }))}
              >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="iteration" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="validaciones" fill="#10b981" name="Validaciones" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

// Helper function (duplicated for component scope)
const getProductivityColor = (score) => {
  if (score >= 70) return "text-green-600";
  if (score >= 50) return "text-amber-600";
  return "text-red-600";
};

export default MetricasValidadorPage;
