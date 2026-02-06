import { useState, useEffect } from "react";
import { getIterations, getIterationPetitions, submitFeedback, getExportUrl } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Slider } from "@/components/ui/slider";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import {
  RefreshCw,
  CheckCircle2,
  Clock,
  MessageSquare,
  Download,
  Star,
  Send,
  Eye,
} from "lucide-react";

const statusLabels = {
  pending: "Pendiente",
  in_progress: "En Progreso",
  awaiting_feedback: "Esperando Retroalimentación",
  completed: "Completada",
};

export const IteracionesPage = () => {
  const [iterations, setIterations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedIteration, setSelectedIteration] = useState(null);
  const [petitions, setPetitions] = useState([]);
  const [feedbacks, setFeedbacks] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [reviewDialogOpen, setReviewDialogOpen] = useState(false);
  const [selectedPetition, setSelectedPetition] = useState(null);

  const fetchIterations = async () => {
    try {
      const response = await getIterations();
      setIterations(response.data);
    } catch (error) {
      toast.error("Error al cargar iteraciones");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIterations();
  }, []);

  const handleSelectIteration = async (iteration) => {
    setSelectedIteration(iteration);
    try {
      const response = await getIterationPetitions(iteration.id);
      setPetitions(response.data);
      // Initialize feedbacks
      const initialFeedbacks = {};
      response.data.forEach((p) => {
        initialFeedbacks[p.id] = p.human_score !== null ? p.human_score : 3;
      });
      setFeedbacks(initialFeedbacks);
    } catch (error) {
      toast.error("Error al cargar peticiones");
    }
  };

  const handleFeedbackChange = (petitionId, value) => {
    setFeedbacks((prev) => ({
      ...prev,
      [petitionId]: value[0],
    }));
  };

  const handleSubmitFeedback = async () => {
    if (!selectedIteration) return;
    
    setSubmitting(true);
    try {
      const feedbackData = {
        iteration_id: selectedIteration.id,
        feedbacks: Object.entries(feedbacks).map(([petition_id, score]) => ({
          petition_id,
          score,
        })),
      };
      
      const response = await submitFeedback(feedbackData);
      toast.success(`Retroalimentación enviada. Calidad promedio: ${response.data.avg_quality.toFixed(1)}`);
      fetchIterations();
      setSelectedIteration(null);
      setPetitions([]);
    } catch (error) {
      toast.error("Error al enviar retroalimentación");
    } finally {
      setSubmitting(false);
    }
  };

  const handleViewPetition = (petition) => {
    setSelectedPetition(petition);
    setReviewDialogOpen(true);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="iteraciones-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-heading font-bold text-foreground">
          Iteraciones de Entrenamiento
        </h1>
        <p className="text-muted-foreground mt-1">
          Revise y califique las respuestas generadas por el modelo
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Iterations List */}
        <Card className="lg:col-span-1" data-testid="iterations-list-card">
          <CardHeader>
            <CardTitle>Historial</CardTitle>
            <CardDescription>
              {iterations.length} iteraciones registradas
            </CardDescription>
          </CardHeader>
          <CardContent>
            {iterations.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <Clock className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>No hay iteraciones aún</p>
                <p className="text-sm">Inicie una desde el Dashboard</p>
              </div>
            ) : (
              <div className="space-y-2">
                {iterations.map((iteration) => (
                  <button
                    key={iteration.id}
                    onClick={() => handleSelectIteration(iteration)}
                    className={`w-full text-left p-3 rounded-md border transition-colors ${
                      selectedIteration?.id === iteration.id
                        ? "border-primary bg-primary/5"
                        : "border-border hover:border-primary/50 hover:bg-muted/50"
                    }`}
                    data-testid={`iteration-${iteration.iteration_number}`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-medium">Iteración #{iteration.iteration_number}</span>
                      <Badge
                        variant="outline"
                        className={
                          iteration.status === "completed"
                            ? "bg-teal-50 text-teal-700 border-teal-200"
                            : iteration.status === "awaiting_feedback"
                            ? "bg-amber-50 text-amber-700 border-amber-200"
                            : ""
                        }
                      >
                        {statusLabels[iteration.status] || iteration.status}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between text-sm text-muted-foreground">
                      <span>{iteration.processed_questions} preguntas</span>
                      {iteration.avg_quality > 0 && (
                        <span className="flex items-center gap-1">
                          <Star className="h-3.5 w-3.5 text-amber-500" />
                          {iteration.avg_quality.toFixed(1)}
                        </span>
                      )}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Petitions Review */}
        <Card className="lg:col-span-2" data-testid="petitions-review-card">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <MessageSquare className="h-5 w-5" />
                  Revisión de Respuestas
                </CardTitle>
                <CardDescription>
                  {selectedIteration
                    ? `Iteración #${selectedIteration.iteration_number} - ${petitions.length} respuestas`
                    : "Seleccione una iteración para revisar"
                  }
                </CardDescription>
              </div>
              {selectedIteration && (
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => window.open(getExportUrl(selectedIteration.iteration_number), '_blank')}
                    data-testid="export-iteration-btn"
                  >
                    <Download className="h-4 w-4 mr-2" />
                    Exportar
                  </Button>
                </div>
              )}
            </div>
          </CardHeader>
          <CardContent>
            {!selectedIteration ? (
              <div className="text-center py-12 text-muted-foreground">
                <Eye className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>Seleccione una iteración del historial</p>
              </div>
            ) : (
              <div className="space-y-4">
                <ScrollArea className="h-[500px] pr-4">
                  <Accordion type="single" collapsible className="space-y-2">
                    {petitions.map((petition, index) => (
                      <AccordionItem
                        key={petition.id}
                        value={petition.id}
                        className="border rounded-md px-4"
                      >
                        <AccordionTrigger className="hover:no-underline">
                          <div className="flex items-center justify-between w-full pr-4">
                            <span className="text-left font-medium truncate max-w-md">
                              {index + 1}. {petition.question.substring(0, 80)}...
                            </span>
                            <div className="flex items-center gap-2">
                              {petition.is_cached && (
                                <Badge variant="secondary" className="text-xs">
                                  Caché
                                </Badge>
                              )}
                              <Badge
                                variant="outline"
                                className={
                                  feedbacks[petition.id] >= 4
                                    ? "bg-teal-50 text-teal-700"
                                    : feedbacks[petition.id] >= 3
                                    ? "bg-amber-50 text-amber-700"
                                    : "bg-red-50 text-red-700"
                                }
                              >
                                {feedbacks[petition.id]?.toFixed(1) || "3.0"}
                              </Badge>
                            </div>
                          </div>
                        </AccordionTrigger>
                        <AccordionContent className="pt-4 space-y-4">
                          <div>
                            <p className="text-sm font-medium text-muted-foreground mb-1">Pregunta:</p>
                            <p className="text-sm bg-muted p-3 rounded-md">{petition.question}</p>
                          </div>
                          <div>
                            <p className="text-sm font-medium text-muted-foreground mb-1">Respuesta Generada:</p>
                            <p className="text-sm bg-muted p-3 rounded-md whitespace-pre-wrap">
                              {petition.response || "Sin respuesta generada"}
                            </p>
                          </div>
                          <div>
                            <p className="text-sm font-medium text-muted-foreground mb-2">
                              Calificación: {feedbacks[petition.id]?.toFixed(1) || "3.0"} / 5.0
                            </p>
                            <Slider
                              value={[feedbacks[petition.id] || 3]}
                              onValueChange={(value) => handleFeedbackChange(petition.id, value)}
                              max={5}
                              min={0}
                              step={0.5}
                              className="w-full"
                              data-testid={`slider-${petition.id}`}
                            />
                            <div className="flex justify-between text-xs text-muted-foreground mt-1">
                              <span>Deficiente</span>
                              <span>Aceptable</span>
                              <span>Excelente</span>
                            </div>
                          </div>
                        </AccordionContent>
                      </AccordionItem>
                    ))}
                  </Accordion>
                </ScrollArea>

                {selectedIteration.status === 'awaiting_feedback' && (
                  <div className="pt-4 border-t">
                    <Button
                      onClick={handleSubmitFeedback}
                      disabled={submitting}
                      className="w-full"
                      data-testid="submit-feedback-btn"
                    >
                      {submitting ? (
                        <>
                          <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                          Enviando...
                        </>
                      ) : (
                        <>
                          <Send className="h-4 w-4 mr-2" />
                          Enviar Retroalimentación
                        </>
                      )}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Review Dialog */}
      <Dialog open={reviewDialogOpen} onOpenChange={setReviewDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Detalle de Petición</DialogTitle>
            <DialogDescription>
              Revise la pregunta y respuesta generada
            </DialogDescription>
          </DialogHeader>
          {selectedPetition && (
            <div className="space-y-4">
              <div>
                <p className="text-sm font-medium text-muted-foreground mb-1">Pregunta:</p>
                <p className="text-sm bg-muted p-3 rounded-md">{selectedPetition.question}</p>
              </div>
              <div>
                <p className="text-sm font-medium text-muted-foreground mb-1">Respuesta:</p>
                <p className="text-sm bg-muted p-3 rounded-md whitespace-pre-wrap">
                  {selectedPetition.response || "Sin respuesta"}
                </p>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};
