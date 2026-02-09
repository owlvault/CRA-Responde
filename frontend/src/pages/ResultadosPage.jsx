import { useState, useEffect } from "react";
import { getPetitions, getExportAllUrl, getExportFinalUrl, getStats, generateFailureReport, getTechnicalLogUrl, getNoDataSummaryDownloadUrl } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  FileText,
  Download,
  Search,
  RefreshCw,
  Eye,
  CheckCircle2,
  Clock,
  Star,
  FileWarning,
  FileCode,
  AlertTriangle,
  FileQuestion,
} from "lucide-react";

export const ResultadosPage = () => {
  const [petitions, setPetitions] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(0);
  const [filter, setFilter] = useState("all");
  const [selectedPetition, setSelectedPetition] = useState(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [stats, setStats] = useState(null);
  const limit = 20;

  const fetchPetitions = async () => {
    setLoading(true);
    try {
      const params = { skip: page * limit, limit };
      if (filter === "processed") params.has_response = true;
      if (filter === "pending") params.has_response = false;
      
      const response = await getPetitions(params);
      setPetitions(response.data.petitions);
      setTotal(response.data.total);
    } catch (error) {
      toast.error("Error al cargar peticiones");
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await getStats();
      setStats(response.data);
    } catch (error) {
      console.error("Error fetching stats");
    }
  };

  useEffect(() => {
    fetchPetitions();
    fetchStats();
  }, [page, filter]);

  const handleViewPetition = (petition) => {
    setSelectedPetition(petition);
    setDialogOpen(true);
  };

  const handleExportAll = () => {
    window.open(getExportAllUrl(), '_blank');
  };

  const handleExportFinal = () => {
    window.open(getExportFinalUrl(), '_blank');
    toast.success("Generando archivo final con respuestas y calificaciones...");
  };

  const handleDownloadNoDataReport = () => {
    window.open(getNoDataSummaryDownloadUrl(), '_blank');
    toast.success("Generando reporte de preguntas sin datos de entrenamiento...");
  };

  const handleGenerateFailureReport = async () => {
    try {
      const response = await generateFailureReport();
      toast.success(`Reporte generado: ${response.data.filename}`);
    } catch (error) {
      toast.error("Error al generar reporte de fallas");
    }
  };

  const handleDownloadTechnicalLog = () => {
    window.open(getTechnicalLogUrl(), '_blank');
    toast.success("Descargando log técnico...");
  };

  const totalPages = Math.ceil(total / limit);

  return (
    <div className="space-y-6" data-testid="resultados-page">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground">
            Resultados
          </h1>
          <p className="text-muted-foreground mt-1">
            Visualice y exporte las respuestas generadas
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <Button variant="outline" onClick={handleDownloadTechnicalLog} data-testid="technical-log-btn">
            <FileCode className="h-4 w-4 mr-2" />
            Log Técnico
          </Button>
          <Button variant="outline" onClick={handleGenerateFailureReport} data-testid="failure-report-btn">
            <FileWarning className="h-4 w-4 mr-2" />
            Reporte de Fallas
          </Button>
          <Button variant="outline" onClick={handleDownloadNoDataReport} data-testid="no-data-report-btn">
            <FileQuestion className="h-4 w-4 mr-2" />
            Sin Datos
          </Button>
          <Button variant="outline" onClick={handleExportAll} data-testid="export-all-btn">
            <Download className="h-4 w-4 mr-2" />
            Exportar Todo
          </Button>
          <Button onClick={handleExportFinal} data-testid="export-final-btn">
            <Download className="h-4 w-4 mr-2" />
            Descargar Resultados Finales
          </Button>
        </div>
      </div>

      {/* Stats Summary */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Total Peticiones</p>
                  <p className="text-2xl font-bold tabular-nums">{stats.total_petitions}</p>
                </div>
                <FileText className="h-8 w-8 text-muted-foreground/50" />
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Procesadas</p>
                  <p className="text-2xl font-bold tabular-nums text-teal-600">{stats.processed_petitions}</p>
                </div>
                <CheckCircle2 className="h-8 w-8 text-teal-600/50" />
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Pendientes</p>
                  <p className="text-2xl font-bold tabular-nums text-amber-600">
                    {stats.unique_petitions - stats.processed_petitions}
                  </p>
                </div>
                <Clock className="h-8 w-8 text-amber-600/50" />
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">Calidad Promedio</p>
                  <p className="text-2xl font-bold tabular-nums">{stats.avg_quality.toFixed(1)}/5</p>
                </div>
                <Star className="h-8 w-8 text-amber-500/50" />
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Petitions Table */}
      <Card data-testid="petitions-table-card">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Lista de Peticiones</CardTitle>
              <CardDescription>
                {total} peticiones en total
              </CardDescription>
            </div>
            <div className="flex items-center gap-3">
              <Select value={filter} onValueChange={(v) => { setFilter(v); setPage(0); }}>
                <SelectTrigger className="w-40" data-testid="filter-select">
                  <SelectValue placeholder="Filtrar" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todas</SelectItem>
                  <SelectItem value="processed">Procesadas</SelectItem>
                  <SelectItem value="pending">Pendientes</SelectItem>
                </SelectContent>
              </Select>
              <Button variant="outline" size="icon" onClick={fetchPetitions} data-testid="refresh-btn">
                <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : petitions.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <FileText className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No hay peticiones para mostrar</p>
            </div>
          ) : (
            <>
              <div className="border rounded-md">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-12">#</TableHead>
                      <TableHead>Pregunta</TableHead>
                      <TableHead className="w-24">Estado</TableHead>
                      <TableHead className="w-24 text-right">Calidad</TableHead>
                      <TableHead className="w-24 text-right">Costo</TableHead>
                      <TableHead className="w-16"></TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {petitions.map((petition, index) => (
                      <TableRow key={petition.id}>
                        <TableCell className="font-mono text-muted-foreground">
                          {page * limit + index + 1}
                        </TableCell>
                        <TableCell className="max-w-md truncate">
                          {petition.question.substring(0, 80)}...
                        </TableCell>
                        <TableCell>
                          {petition.response ? (
                            <Badge variant="outline" className="bg-teal-50 text-teal-700 border-teal-200">
                              Procesada
                            </Badge>
                          ) : (
                            <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200">
                              Pendiente
                            </Badge>
                          )}
                        </TableCell>
                        <TableCell className="text-right tabular-nums">
                          {petition.human_score !== null ? (
                            <span className={
                              petition.human_score >= 4 ? 'text-teal-600' :
                              petition.human_score >= 3 ? 'text-amber-600' : 'text-red-600'
                            }>
                              {petition.human_score.toFixed(1)}
                            </span>
                          ) : '-'}
                        </TableCell>
                        <TableCell className="text-right tabular-nums">
                          ${petition.cost?.toFixed(4) || '0.0000'}
                        </TableCell>
                        <TableCell>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleViewPetition(petition)}
                            data-testid={`view-petition-${petition.id}`}
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>

              {/* Pagination */}
              <div className="flex items-center justify-between mt-4">
                <p className="text-sm text-muted-foreground">
                  Mostrando {page * limit + 1} - {Math.min((page + 1) * limit, total)} de {total}
                </p>
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage(p => Math.max(0, p - 1))}
                    disabled={page === 0}
                    data-testid="prev-page-btn"
                  >
                    Anterior
                  </Button>
                  <span className="text-sm text-muted-foreground px-2">
                    Página {page + 1} de {totalPages || 1}
                  </span>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage(p => p + 1)}
                    disabled={page >= totalPages - 1}
                    data-testid="next-page-btn"
                  >
                    Siguiente
                  </Button>
                </div>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      {/* Detail Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="max-w-3xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Detalle de Petición</DialogTitle>
            <DialogDescription>
              Información completa de la petición y respuesta
            </DialogDescription>
          </DialogHeader>
          {selectedPetition && (
            <div className="space-y-4">
              <div>
                <p className="text-sm font-medium text-muted-foreground mb-2">Pregunta:</p>
                <div className="bg-muted p-4 rounded-md">
                  <p className="text-sm whitespace-pre-wrap">{selectedPetition.question}</p>
                </div>
              </div>
              
              <div>
                <p className="text-sm font-medium text-muted-foreground mb-2">Respuesta Generada:</p>
                <div className="bg-muted p-4 rounded-md">
                  <p className="text-sm whitespace-pre-wrap">
                    {selectedPetition.response || "Sin respuesta generada aún"}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4 border-t">
                <div>
                  <p className="text-sm text-muted-foreground">Calificación Humana</p>
                  <p className="font-medium">
                    {selectedPetition.human_score !== null ? selectedPetition.human_score.toFixed(1) : '-'} / 5
                  </p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Iteración</p>
                  <p className="font-medium">
                    #{selectedPetition.iteration_generated || '-'}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Tokens (In/Out)</p>
                  <p className="font-medium font-mono">
                    {selectedPetition.tokens_input || 0} / {selectedPetition.tokens_output || 0}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Costo</p>
                  <p className="font-medium font-mono">
                    ${selectedPetition.cost?.toFixed(4) || '0.0000'}
                  </p>
                </div>
              </div>

              <div className="flex gap-2 pt-4 border-t">
                {selectedPetition.is_cached && (
                  <Badge variant="secondary">Respuesta en Caché</Badge>
                )}
                {selectedPetition.is_approved && (
                  <Badge className="bg-teal-100 text-teal-700">Aprobada</Badge>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};
