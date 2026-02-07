import { useState, useEffect, useCallback } from "react";
import { useAuth } from "@/context/AuthContext";
import { getIterations, getIterationPetitions, submitFeedback, getExportUrl, getMyPetitions, submitValidatorFeedback } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  RefreshCw,
  CheckCircle2,
  Clock,
  MessageSquare,
  Download,
  Star,
  Send,
  Eye,
  ChevronLeft,
  ChevronRight,
  Target,
  FileText,
  Scale,
  Lightbulb,
  AlertTriangle,
  ThumbsUp,
  ThumbsDown,
  Edit3,
  BookOpen,
  Keyboard,
  Info,
} from "lucide-react";

const statusLabels = {
  pending: "Pendiente",
  in_progress: "En Progreso",
  awaiting_feedback: "Esperando Retroalimentación",
  completed: "Completada",
};

// Rúbrica de evaluación
const RUBRICA = [
  {
    id: "precision",
    name: "Precisión",
    description: "¿La información es correcta según la metodología tarifaria?",
    peso: 30,
    icon: Target,
  },
  {
    id: "completitud",
    name: "Completitud",
    description: "¿Responde todos los aspectos de la petición ciudadana?",
    peso: 25,
    icon: CheckCircle2,
  },
  {
    id: "claridad",
    name: "Claridad",
    description: "¿Es comprensible para el ciudadano promedio?",
    peso: 20,
    icon: Lightbulb,
  },
  {
    id: "tono",
    name: "Tono Jurídico",
    description: "¿Cumple con la formalidad del derecho de petición?",
    peso: 15,
    icon: Scale,
  },
  {
    id: "citacion",
    name: "Citación",
    description: "¿Referencia correctamente las normas aplicables?",
    peso: 10,
    icon: BookOpen,
  },
];

const getScoreColor = (score) => {
  if (score >= 4) return "text-teal-600";
  if (score >= 3) return "text-amber-600";
  return "text-red-600";
};

const getScoreBg = (score) => {
  if (score >= 4) return "bg-teal-100 border-teal-200";
  if (score >= 3) return "bg-amber-100 border-amber-200";
  return "bg-red-100 border-red-200";
};

const getScoreLabel = (score) => {
  if (score >= 4.5) return "Excelente";
  if (score >= 4) return "Muy Bueno";
  if (score >= 3) return "Aceptable";
  if (score >= 2) return "Deficiente";
  return "Inaceptable";
};

export const IteracionesPage = () => {
  const { isAdmin, isValidator } = useAuth();
  const [iterations, setIterations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedIteration, setSelectedIteration] = useState(null);
  const [petitions, setPetitions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [feedbacks, setFeedbacks] = useState({});
  const [rubricScores, setRubricScores] = useState({});
  const [comments, setComments] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [viewMode, setViewMode] = useState("validation"); // "validation" or "list"
  const [editedResponse, setEditedResponse] = useState("");
  const [isEditing, setIsEditing] = useState(false);
  const [validatorPetitions, setValidatorPetitions] = useState(null); // For validator-specific petitions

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

  // Fetch petitions assigned to validator
  const fetchValidatorPetitions = async () => {
    try {
      const response = await getMyPetitions();
      setValidatorPetitions(response.data);
      return response.data;
    } catch (error) {
      toast.error("Error al cargar peticiones asignadas");
      return null;
    }
  };

  useEffect(() => {
    const init = async () => {
      await fetchIterations();
      // If user is validator, also fetch their assigned petitions
      if (isValidator) {
        await fetchValidatorPetitions();
      }
    };
    init();
  }, [isValidator]);

  const handleSelectIteration = async (iteration) => {
    setSelectedIteration(iteration);
    setCurrentIndex(0);
    setViewMode("validation");
    try {
      let petitionsData;
      
      if (isValidator) {
        // Validators see only their assigned petitions for this iteration
        const validatorData = await fetchValidatorPetitions();
        if (validatorData) {
          petitionsData = validatorData.petitions.filter(
            p => p.iteration_generated === iteration.iteration_number
          );
        } else {
          petitionsData = [];
        }
      } else {
        // Admins see all petitions
        const response = await getIterationPetitions(iteration.id);
        petitionsData = response.data;
      }
      
      setPetitions(petitionsData);
      
      // Initialize all states
      const initialFeedbacks = {};
      const initialRubric = {};
      const initialComments = {};
      
      petitionsData.forEach((p) => {
        const score = p.human_score !== null ? p.human_score : 3;
        initialFeedbacks[p.id] = score;
        initialRubric[p.id] = {
          precision: score,
          completitud: score,
          claridad: score,
          tono: score,
          citacion: score,
        };
        initialComments[p.id] = "";
      });
      
      setFeedbacks(initialFeedbacks);
      setRubricScores(initialRubric);
      setComments(initialComments);
    } catch (error) {
      toast.error("Error al cargar peticiones");
    }
  };

  const currentPetition = petitions[currentIndex];

  // Calculate weighted score from rubric
  const calculateWeightedScore = (petitionId) => {
    const scores = rubricScores[petitionId];
    if (!scores) return 3;
    
    let weightedSum = 0;
    let totalWeight = 0;
    
    RUBRICA.forEach((criterio) => {
      weightedSum += (scores[criterio.id] || 3) * criterio.peso;
      totalWeight += criterio.peso;
    });
    
    return weightedSum / totalWeight;
  };

  // Update rubric score and recalculate total
  const handleRubricChange = (criterioId, value) => {
    if (!currentPetition) return;
    
    const newRubricScores = {
      ...rubricScores,
      [currentPetition.id]: {
        ...rubricScores[currentPetition.id],
        [criterioId]: value[0],
      },
    };
    setRubricScores(newRubricScores);
    
    // Recalculate weighted score
    const newScore = calculateWeightedScore(currentPetition.id);
    setFeedbacks((prev) => ({
      ...prev,
      [currentPetition.id]: Math.round(newScore * 10) / 10,
    }));
  };

  // Navigation
  const goToNext = useCallback(() => {
    if (currentIndex < petitions.length - 1) {
      setCurrentIndex((prev) => prev + 1);
      setIsEditing(false);
    }
  }, [currentIndex, petitions.length]);

  const goToPrev = useCallback(() => {
    if (currentIndex > 0) {
      setCurrentIndex((prev) => prev - 1);
      setIsEditing(false);
    }
  }, [currentIndex]);

  // Quick actions
  const handleQuickApprove = () => {
    if (!currentPetition) return;
    
    const newRubricScores = {
      ...rubricScores,
      [currentPetition.id]: {
        precision: 5,
        completitud: 5,
        claridad: 5,
        tono: 5,
        citacion: 5,
      },
    };
    setRubricScores(newRubricScores);
    setFeedbacks((prev) => ({ ...prev, [currentPetition.id]: 5 }));
    
    toast.success("Respuesta marcada como Excelente");
    
    // Auto-advance after short delay
    setTimeout(() => {
      if (currentIndex < petitions.length - 1) {
        goToNext();
      }
    }, 500);
  };

  const handleQuickReject = () => {
    if (!currentPetition) return;
    
    const newRubricScores = {
      ...rubricScores,
      [currentPetition.id]: {
        precision: 1,
        completitud: 1,
        claridad: 1,
        tono: 1,
        citacion: 1,
      },
    };
    setRubricScores(newRubricScores);
    setFeedbacks((prev) => ({ ...prev, [currentPetition.id]: 1 }));
    
    toast.info("Respuesta marcada como Inaceptable");
  };

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyPress = (e) => {
      if (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT") return;
      
      switch (e.key) {
        case "ArrowRight":
          goToNext();
          break;
        case "ArrowLeft":
          goToPrev();
          break;
        case "1":
          handleQuickReject();
          break;
        case "5":
          handleQuickApprove();
          break;
        default:
          break;
      }
    };

    window.addEventListener("keydown", handleKeyPress);
    return () => window.removeEventListener("keydown", handleKeyPress);
  }, [goToNext, goToPrev, currentPetition]);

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
      
      // Use the appropriate endpoint based on role
      const response = isValidator 
        ? await submitValidatorFeedback(feedbackData)
        : await submitFeedback(feedbackData);
        
      toast.success(`Retroalimentación enviada. Calidad promedio: ${response.data.avg_quality.toFixed(1)}`);
      fetchIterations();
      setSelectedIteration(null);
      setPetitions([]);
      
      // Refresh validator petitions if validator
      if (isValidator) {
        fetchValidatorPetitions();
      }
    } catch (error) {
      toast.error("Error al enviar retroalimentación");
    } finally {
      setSubmitting(false);
    }
  };

  // Calculate progress
  const evaluatedCount = Object.values(feedbacks).filter((f) => f !== 3).length;
  const progressPercent = petitions.length > 0 ? (evaluatedCount / petitions.length) * 100 : 0;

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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground">
            Validación de Respuestas
          </h1>
          <p className="text-muted-foreground mt-1">
            Evalúe la calidad de las respuestas generadas por IA
          </p>
        </div>
        {selectedIteration && (
          <div className="flex items-center gap-3">
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="outline" size="sm">
                    <Keyboard className="h-4 w-4 mr-2" />
                    Atajos
                  </Button>
                </TooltipTrigger>
                <TooltipContent side="bottom" className="w-64">
                  <div className="space-y-2 text-sm">
                    <p><kbd className="px-1 bg-muted rounded">←</kbd> <kbd className="px-1 bg-muted rounded">→</kbd> Navegar</p>
                    <p><kbd className="px-1 bg-muted rounded">5</kbd> Aprobar rápido</p>
                    <p><kbd className="px-1 bg-muted rounded">1</kbd> Rechazar rápido</p>
                  </div>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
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

      {!selectedIteration ? (
        /* Iterations List */
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {iterations.length === 0 ? (
            <Card className="col-span-full">
              <CardContent className="py-12 text-center text-muted-foreground">
                <Clock className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p className="text-lg font-medium">No hay iteraciones</p>
                <p className="text-sm">Inicie una nueva iteración desde el Dashboard</p>
              </CardContent>
            </Card>
          ) : (
            iterations.map((iteration) => (
              <Card
                key={iteration.id}
                className={`cursor-pointer transition-all hover:shadow-md ${
                  iteration.status === "awaiting_feedback" ? "border-amber-300 bg-amber-50/30" : ""
                }`}
                onClick={() => handleSelectIteration(iteration)}
                data-testid={`iteration-card-${iteration.iteration_number}`}
              >
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">Iteración #{iteration.iteration_number}</CardTitle>
                    <Badge
                      className={
                        iteration.status === "completed"
                          ? "bg-teal-100 text-teal-700"
                          : iteration.status === "awaiting_feedback"
                          ? "bg-amber-100 text-amber-700"
                          : "bg-slate-100 text-slate-700"
                      }
                    >
                      {statusLabels[iteration.status]}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="text-muted-foreground">Preguntas</p>
                      <p className="font-medium text-lg">{iteration.processed_questions}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Calidad</p>
                      <p className={`font-medium text-lg ${getScoreColor(iteration.avg_quality)}`}>
                        {iteration.avg_quality > 0 ? iteration.avg_quality.toFixed(1) : "-"}/5
                      </p>
                    </div>
                  </div>
                  {iteration.status === "awaiting_feedback" && (
                    <div className="mt-3 pt-3 border-t">
                      <p className="text-sm text-amber-700 flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4" />
                        Requiere validación
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))
          )}
        </div>
      ) : (
        /* Validation Interface */
        <div className="space-y-4">
          {/* Progress Bar */}
          <Card>
            <CardContent className="py-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium">
                  Progreso de Validación: {currentIndex + 1} de {petitions.length}
                </span>
                <span className="text-sm text-muted-foreground">
                  {evaluatedCount} evaluadas ({Math.round(progressPercent)}%)
                </span>
              </div>
              <Progress value={progressPercent} className="h-2" />
            </CardContent>
          </Card>

          {currentPetition && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
              {/* Left Panel - Petition */}
              <Card className="lg:col-span-4" data-testid="petition-panel">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <MessageSquare className="h-4 w-4" />
                    Petición Ciudadana
                  </CardTitle>
                  <CardDescription>
                    #{currentIndex + 1} de {petitions.length}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[400px]">
                    <div className="space-y-4">
                      <div className="bg-muted/50 p-4 rounded-md">
                        <p className="text-sm whitespace-pre-wrap">{currentPetition.question}</p>
                      </div>
                      
                      {currentPetition.is_cached && (
                        <Badge variant="secondary" className="text-xs">
                          <RefreshCw className="h-3 w-3 mr-1" />
                          Respuesta en Caché
                        </Badge>
                      )}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>

              {/* Center Panel - Response */}
              <Card className="lg:col-span-5" data-testid="response-panel">
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base flex items-center gap-2">
                      <FileText className="h-4 w-4" />
                      Respuesta Generada
                    </CardTitle>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setIsEditing(!isEditing);
                        setEditedResponse(currentPetition.response || "");
                      }}
                      data-testid="edit-response-btn"
                    >
                      <Edit3 className="h-4 w-4 mr-1" />
                      {isEditing ? "Cancelar" : "Editar"}
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[400px]">
                    {isEditing ? (
                      <Textarea
                        value={editedResponse}
                        onChange={(e) => setEditedResponse(e.target.value)}
                        className="min-h-[350px] text-sm"
                        placeholder="Edite la respuesta..."
                      />
                    ) : (
                      <div className="bg-muted/50 p-4 rounded-md">
                        <p className="text-sm whitespace-pre-wrap">
                          {currentPetition.response || "Sin respuesta generada"}
                        </p>
                      </div>
                    )}
                  </ScrollArea>
                </CardContent>
              </Card>

              {/* Right Panel - Evaluation */}
              <Card className="lg:col-span-3" data-testid="evaluation-panel">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Star className="h-4 w-4" />
                    Evaluación
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[400px] pr-2">
                    <div className="space-y-4">
                      {/* Quick Actions */}
                      <div className="flex gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          className="flex-1 text-teal-600 border-teal-200 hover:bg-teal-50"
                          onClick={handleQuickApprove}
                          data-testid="quick-approve-btn"
                        >
                          <ThumbsUp className="h-4 w-4 mr-1" />
                          Aprobar
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          className="flex-1 text-red-600 border-red-200 hover:bg-red-50"
                          onClick={handleQuickReject}
                          data-testid="quick-reject-btn"
                        >
                          <ThumbsDown className="h-4 w-4 mr-1" />
                          Rechazar
                        </Button>
                      </div>

                      <Separator />

                      {/* Rubric */}
                      <div className="space-y-4">
                        <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                          Rúbrica de Evaluación
                        </p>
                        
                        {RUBRICA.map((criterio) => {
                          const CriterioIcon = criterio.icon;
                          const score = rubricScores[currentPetition.id]?.[criterio.id] || 3;
                          
                          return (
                            <div key={criterio.id} className="space-y-2">
                              <div className="flex items-center justify-between">
                                <TooltipProvider>
                                  <Tooltip>
                                    <TooltipTrigger asChild>
                                      <div className="flex items-center gap-2 text-sm cursor-help">
                                        <CriterioIcon className="h-3.5 w-3.5 text-muted-foreground" />
                                        <span>{criterio.name}</span>
                                        <span className="text-xs text-muted-foreground">({criterio.peso}%)</span>
                                      </div>
                                    </TooltipTrigger>
                                    <TooltipContent>
                                      <p className="max-w-xs">{criterio.description}</p>
                                    </TooltipContent>
                                  </Tooltip>
                                </TooltipProvider>
                                <span className={`text-sm font-medium ${getScoreColor(score)}`}>
                                  {score.toFixed(1)}
                                </span>
                              </div>
                              <Slider
                                value={[score]}
                                onValueChange={(value) => handleRubricChange(criterio.id, value)}
                                max={5}
                                min={1}
                                step={0.5}
                                className="w-full"
                                data-testid={`rubric-${criterio.id}`}
                              />
                            </div>
                          );
                        })}
                      </div>

                      <Separator />

                      {/* Final Score */}
                      <div className={`p-4 rounded-md border ${getScoreBg(feedbacks[currentPetition.id] || 3)}`}>
                        <div className="text-center">
                          <p className="text-xs text-muted-foreground mb-1">Calificación Final</p>
                          <p className={`text-3xl font-bold ${getScoreColor(feedbacks[currentPetition.id] || 3)}`}>
                            {(feedbacks[currentPetition.id] || 3).toFixed(1)}
                          </p>
                          <p className={`text-sm ${getScoreColor(feedbacks[currentPetition.id] || 3)}`}>
                            {getScoreLabel(feedbacks[currentPetition.id] || 3)}
                          </p>
                        </div>
                      </div>

                      {/* Comment */}
                      <div className="space-y-2">
                        <p className="text-xs font-medium text-muted-foreground">
                          Comentario (opcional)
                        </p>
                        <Textarea
                          value={comments[currentPetition.id] || ""}
                          onChange={(e) => setComments((prev) => ({
                            ...prev,
                            [currentPetition.id]: e.target.value,
                          }))}
                          placeholder="Agregue observaciones para mejorar..."
                          className="text-sm h-20"
                          data-testid="comment-textarea"
                        />
                      </div>
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>
          )}

          {/* Navigation & Submit */}
          <Card>
            <CardContent className="py-4">
              <div className="flex items-center justify-between">
                <Button
                  variant="outline"
                  onClick={goToPrev}
                  disabled={currentIndex === 0}
                  data-testid="prev-btn"
                >
                  <ChevronLeft className="h-4 w-4 mr-1" />
                  Anterior
                </Button>

                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    onClick={() => {
                      setSelectedIteration(null);
                      setPetitions([]);
                    }}
                  >
                    Volver a Lista
                  </Button>
                  
                  {selectedIteration?.status === 'awaiting_feedback' && (
                    <Button
                      onClick={handleSubmitFeedback}
                      disabled={submitting}
                      className="bg-teal-600 hover:bg-teal-700"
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
                          Enviar Evaluación ({petitions.length} respuestas)
                        </>
                      )}
                    </Button>
                  )}
                </div>

                <Button
                  variant="outline"
                  onClick={goToNext}
                  disabled={currentIndex >= petitions.length - 1}
                  data-testid="next-btn"
                >
                  Siguiente
                  <ChevronRight className="h-4 w-4 ml-1" />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};
