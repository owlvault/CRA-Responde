import { useState, useEffect } from "react";
import { getHumanVsAiComparison } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ZAxis,
  BarChart,
  Bar,
  Legend,
  LineChart,
  Line,
} from "recharts";
import {
  GitCompare,
  TrendingUp,
  AlertTriangle,
  Target,
  Loader2,
  Info,
  CheckCircle2,
  XCircle,
} from "lucide-react";

const CustomTooltip = ({ active, payload }) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    return (
      <div className="bg-popover border rounded-lg shadow-lg p-3 max-w-xs">
        <p className="text-sm font-medium mb-2 line-clamp-2">{data.question_preview}</p>
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div>
            <span className="text-muted-foreground">Humano:</span>
            <span className="ml-1 font-bold text-blue-600">{data.human_score}</span>
          </div>
          <div>
            <span className="text-muted-foreground">IA:</span>
            <span className="ml-1 font-bold text-green-600">{data.ai_score}</span>
          </div>
          <div className="col-span-2">
            <span className="text-muted-foreground">Discrepancia:</span>
            <span className={`ml-1 font-bold ${data.discrepancy > 2 ? 'text-red-600' : data.discrepancy > 1 ? 'text-amber-600' : 'text-green-600'}`}>
              {data.discrepancy}
            </span>
          </div>
        </div>
      </div>
    );
  }
  return null;
};

export const ComparacionPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await getHumanVsAiComparison();
        setData(response.data);
      } catch (err) {
        setError("Error al cargar datos de comparación");
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (error) {
    return (
      <Alert variant="destructive">
        <AlertTriangle className="h-4 w-4" />
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    );
  }

  const { scatter_data, statistics, outliers, by_iteration } = data || {};

  const getCorrelationLabel = (corr) => {
    if (corr >= 0.8) return { label: "Muy Alta", color: "text-green-600" };
    if (corr >= 0.6) return { label: "Alta", color: "text-blue-600" };
    if (corr >= 0.4) return { label: "Moderada", color: "text-amber-600" };
    return { label: "Baja", color: "text-red-600" };
  };

  const correlationInfo = getCorrelationLabel(statistics?.correlation || 0);

  return (
    <div className="space-y-6" data-testid="comparacion-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-heading font-bold text-foreground flex items-center gap-2">
          <GitCompare className="h-6 w-6" />
          Comparación Humano vs IA
        </h1>
        <p className="text-muted-foreground mt-1">
          Análisis de correlación entre evaluaciones humanas y del modelo juez
        </p>
      </div>

      {scatter_data?.length === 0 ? (
        <Alert>
          <Info className="h-4 w-4" />
          <AlertDescription>
            No hay datos de comparación disponibles. Asegúrate de tener peticiones con evaluaciones tanto humanas como de IA.
          </AlertDescription>
        </Alert>
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                  <Target className="h-4 w-4" />
                  Respuestas Comparadas
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold">{statistics?.total_compared || 0}</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                  <TrendingUp className="h-4 w-4" />
                  Correlación
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-3xl font-bold ${correlationInfo.color}`}>
                  {statistics?.correlation || 0}
                </p>
                <p className="text-xs text-muted-foreground">{correlationInfo.label}</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4" />
                  Tasa de Acuerdo
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-green-600">{statistics?.agreement_rate || 0}%</p>
                <p className="text-xs text-muted-foreground">Diferencia ≤ 1 punto</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4" />
                  Discrepancia Promedio
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className={`text-3xl font-bold ${statistics?.avg_discrepancy > 1.5 ? 'text-red-600' : statistics?.avg_discrepancy > 1 ? 'text-amber-600' : 'text-green-600'}`}>
                  {statistics?.avg_discrepancy || 0}
                </p>
              </CardContent>
            </Card>
          </div>

          <Tabs defaultValue="scatter" className="space-y-4">
            <TabsList>
              <TabsTrigger value="scatter">Gráfico de Dispersión</TabsTrigger>
              <TabsTrigger value="outliers">Casos Atípicos</TabsTrigger>
              <TabsTrigger value="iterations">Por Iteración</TabsTrigger>
            </TabsList>

            {/* Scatter Plot Tab */}
            <TabsContent value="scatter">
              <Card>
                <CardHeader>
                  <CardTitle>Dispersión: Score Humano vs Score IA</CardTitle>
                  <CardDescription>
                    Cada punto representa una respuesta evaluada. Los puntos cercanos a la línea diagonal indican mayor acuerdo.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ResponsiveContainer width="100%" height={500}>
                    <ScatterChart margin={{ top: 20, right: 20, bottom: 40, left: 40 }}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis 
                        type="number" 
                        dataKey="human_score" 
                        name="Score Humano" 
                        domain={[0, 5]} 
                        label={{ value: 'Score Humano', position: 'bottom', offset: 20 }}
                      />
                      <YAxis 
                        type="number" 
                        dataKey="ai_score" 
                        name="Score IA" 
                        domain={[0, 5]}
                        label={{ value: 'Score IA', angle: -90, position: 'insideLeft' }}
                      />
                      <ZAxis type="number" dataKey="discrepancy" range={[50, 200]} />
                      <Tooltip content={<CustomTooltip />} />
                      {/* Perfect agreement line */}
                      <ReferenceLine 
                        segment={[{ x: 0, y: 0 }, { x: 5, y: 5 }]} 
                        stroke="#22c55e" 
                        strokeDasharray="5 5"
                        label={{ value: 'Acuerdo perfecto', position: 'insideTopRight' }}
                      />
                      {/* ±1 band */}
                      <ReferenceLine 
                        segment={[{ x: 0, y: 1 }, { x: 4, y: 5 }]} 
                        stroke="#eab308" 
                        strokeDasharray="3 3"
                        strokeOpacity={0.5}
                      />
                      <ReferenceLine 
                        segment={[{ x: 1, y: 0 }, { x: 5, y: 4 }]} 
                        stroke="#eab308" 
                        strokeDasharray="3 3"
                        strokeOpacity={0.5}
                      />
                      <Scatter 
                        name="Respuestas" 
                        data={scatter_data} 
                        fill="#3b82f6"
                        fillOpacity={0.6}
                      />
                    </ScatterChart>
                  </ResponsiveContainer>
                  <div className="flex justify-center gap-6 mt-4 text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-0.5 bg-green-500" style={{ borderStyle: 'dashed' }}></div>
                      <span className="text-muted-foreground">Acuerdo perfecto</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-0.5 bg-yellow-500" style={{ borderStyle: 'dashed' }}></div>
                      <span className="text-muted-foreground">Banda de acuerdo (±1)</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Outliers Tab */}
            <TabsContent value="outliers">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <AlertTriangle className="h-5 w-5 text-amber-500" />
                    Casos con Mayor Discrepancia
                  </CardTitle>
                  <CardDescription>
                    Respuestas donde humano e IA difieren significativamente (discrepancia {">"} 2)
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {outliers?.length > 0 ? (
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="w-[400px]">Pregunta</TableHead>
                          <TableHead className="text-center">Humano</TableHead>
                          <TableHead className="text-center">IA</TableHead>
                          <TableHead className="text-center">Discrepancia</TableHead>
                          <TableHead className="text-center">Iteración</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {outliers.map((item) => (
                          <TableRow key={item.id}>
                            <TableCell className="font-medium text-sm">
                              {item.question_preview}
                            </TableCell>
                            <TableCell className="text-center">
                              <Badge variant="outline" className="bg-blue-50 text-blue-700">
                                {item.human_score}
                              </Badge>
                            </TableCell>
                            <TableCell className="text-center">
                              <Badge variant="outline" className="bg-green-50 text-green-700">
                                {item.ai_score}
                              </Badge>
                            </TableCell>
                            <TableCell className="text-center">
                              <Badge variant="destructive">
                                {item.discrepancy}
                              </Badge>
                            </TableCell>
                            <TableCell className="text-center">{item.iteration}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  ) : (
                    <div className="text-center py-8 text-muted-foreground">
                      <CheckCircle2 className="h-12 w-12 mx-auto mb-3 text-green-500" />
                      <p>No hay casos con discrepancia mayor a 2 puntos</p>
                      <p className="text-sm">¡Excelente acuerdo entre evaluaciones!</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            {/* By Iteration Tab */}
            <TabsContent value="iterations">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card>
                  <CardHeader>
                    <CardTitle>Comparación por Iteración</CardTitle>
                    <CardDescription>Promedio de scores humano vs IA por iteración</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={by_iteration}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="iteration" label={{ value: 'Iteración', position: 'bottom' }} />
                        <YAxis domain={[0, 5]} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="avg_human" name="Promedio Humano" fill="#3b82f6" />
                        <Bar dataKey="avg_ai" name="Promedio IA" fill="#22c55e" />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Evolución de Discrepancia</CardTitle>
                    <CardDescription>Discrepancia promedio por iteración</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <ResponsiveContainer width="100%" height={300}>
                      <LineChart data={by_iteration}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="iteration" label={{ value: 'Iteración', position: 'bottom' }} />
                        <YAxis domain={[0, 3]} />
                        <Tooltip />
                        <Line 
                          type="monotone" 
                          dataKey="avg_discrepancy" 
                          stroke="#f59e0b" 
                          strokeWidth={2}
                          dot={{ fill: '#f59e0b' }}
                          name="Discrepancia Promedio"
                        />
                        <ReferenceLine y={1} stroke="#22c55e" strokeDasharray="5 5" label="Meta" />
                      </LineChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>

                <Card className="lg:col-span-2">
                  <CardHeader>
                    <CardTitle>Detalle por Iteración</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Iteración</TableHead>
                          <TableHead className="text-center">Comparaciones</TableHead>
                          <TableHead className="text-center">Prom. Humano</TableHead>
                          <TableHead className="text-center">Prom. IA</TableHead>
                          <TableHead className="text-center">Discrepancia</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {by_iteration?.map((iter) => (
                          <TableRow key={iter.iteration}>
                            <TableCell className="font-medium">Iteración {iter.iteration}</TableCell>
                            <TableCell className="text-center">{iter.count}</TableCell>
                            <TableCell className="text-center">
                              <Badge variant="outline" className="bg-blue-50 text-blue-700">
                                {iter.avg_human}
                              </Badge>
                            </TableCell>
                            <TableCell className="text-center">
                              <Badge variant="outline" className="bg-green-50 text-green-700">
                                {iter.avg_ai}
                              </Badge>
                            </TableCell>
                            <TableCell className="text-center">
                              <Badge variant={iter.avg_discrepancy > 1.5 ? "destructive" : iter.avg_discrepancy > 1 ? "secondary" : "default"}>
                                {iter.avg_discrepancy}
                              </Badge>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </CardContent>
                </Card>
              </div>
            </TabsContent>
          </Tabs>

          {/* Interpretation Guide */}
          <Card className="bg-muted/50">
            <CardContent className="pt-6">
              <h3 className="font-medium flex items-center gap-2 mb-3">
                <Info className="h-4 w-4" />
                Guía de Interpretación
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                <div>
                  <p className="font-medium text-green-600">Correlación Alta ({">"} 0.7)</p>
                  <p className="text-muted-foreground">Humano e IA evalúan de forma similar. El modelo juez es confiable.</p>
                </div>
                <div>
                  <p className="font-medium text-amber-600">Correlación Moderada (0.4-0.7)</p>
                  <p className="text-muted-foreground">Hay diferencias. Revisar casos atípicos para calibrar criterios.</p>
                </div>
                <div>
                  <p className="font-medium text-red-600">Correlación Baja ({"<"} 0.4)</p>
                  <p className="text-muted-foreground">Desacuerdo significativo. Ajustar prompt del modelo juez.</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};

export default ComparacionPage;
