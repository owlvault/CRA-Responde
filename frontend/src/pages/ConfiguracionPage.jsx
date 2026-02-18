import { useState, useEffect } from "react";
import { getConfig, updateConfig, resetState } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Separator } from "@/components/ui/separator";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Settings,
  DollarSign,
  Gauge,
  RefreshCw,
  Save,
  Info,
  Trash2,
  RotateCcw,
  Cpu,
} from "lucide-react";

export const ConfiguracionPage = () => {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState({
    cost_per_million_input: 0.075,
    cost_per_million_output: 0.30,
    similarity_threshold: 0.85,
    max_iterations: 5,
    sample_size_per_iteration: 15,
    quality_threshold: 4.0,
    llm_model: "models/gemini-2.5-flash-thinking-exp-0121",
    api_key: "",
  });

  const fetchConfig = async () => {
    try {
      const response = await getConfig();
      setConfig(response.data);
      setFormData({
        cost_per_million_input: response.data.cost_per_million_input,
        cost_per_million_output: response.data.cost_per_million_output,
        similarity_threshold: response.data.similarity_threshold,
        max_iterations: response.data.max_iterations,
        sample_size_per_iteration: response.data.sample_size_per_iteration,
        quality_threshold: response.data.quality_threshold,
        llm_model: response.data.llm_model || "models/gemini-2.5-flash-thinking-exp-0121",
        api_key: "", // Security: don't show full key
      });
    } catch (error) {
      toast.error("Error al cargar configuración");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConfig();
  }, []);

  const handleInputChange = (field, value) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateConfig(formData);
      toast.success("Configuración guardada");
      fetchConfig();
    } catch (error) {
      toast.error("Error al guardar configuración");
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    try {
      await resetState();
      toast.success("Sistema reiniciado. Puede cargar un nuevo archivo desde Ingesta de Datos.");
    } catch (error) {
      toast.error("Error al reiniciar el sistema");
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="configuracion-page">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground">
            Configuración del Sistema
          </h1>
          <p className="text-muted-foreground mt-1">
            Ajuste los parámetros de costos, calidad y procesamiento
          </p>
        </div>
        <Button onClick={handleSave} disabled={saving} data-testid="save-config-btn">
          {saving ? (
            <>
              <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
              Guardando...
            </>
          ) : (
            <>
              <Save className="h-4 w-4 mr-2" />
              Guardar Cambios
            </>
          )}
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* AI Model Configuration */}
        <Card className="lg:col-span-2" data-testid="model-config-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-5 w-5" />
              Configuración de Modelo IA
            </CardTitle>
            <CardDescription>
              Seleccione el modelo de lenguaje y configure su llave de acceso
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <Label htmlFor="llm-model">Modelo de Lenguaje</Label>
                <Select
                  value={formData.llm_model}
                  onValueChange={(value) => handleInputChange("llm_model", value)}
                >
                  <SelectTrigger id="llm-model">
                    <SelectValue placeholder="Seleccione un modelo" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="models/gemini-2.5-flash-thinking-exp-0121">Gemini 2.5 Flash (Thinking Exp)</SelectItem>
                    <SelectItem value="gemini-1.5-flash-8b">Gemini 1.5 Flash-8b (Recomendado/Gratuito)</SelectItem>
                    <SelectItem value="gemini-1.5-flash-001">Gemini 1.5 Flash (Estándar)</SelectItem>
                    <SelectItem value="gemini-1.5-pro-001">Gemini 1.5 Pro (Potente/Costoso)</SelectItem>
                    <SelectItem value="gemini-2.0-flash-exp">Gemini 2.0 Flash (Experimental)</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground">
                  "Flash-8b" es la opción más rápida y económica. "Thinking Exp" es la más capaz para razonamiento complejo.
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="api-key">API Key de Google (Opcional)</Label>
                <Input
                  id="api-key"
                  type="password"
                  placeholder="Sobrescribir API Key actual..."
                  value={formData.api_key}
                  onChange={(e) => handleInputChange("api_key", e.target.value)}
                  className="font-mono"
                />
                <p className="text-xs text-muted-foreground">
                  Deje en blanco para usar la clave configurada en el servidor (.env)
                </p>
              </div>
            </div>

            <div className="mt-6">
              <h4 className="font-medium mb-3 flex items-center gap-2">
                <DollarSign className="h-4 w-4" />
                Comparativo de Costos Estimados (por 1M tokens)
              </h4>
              <div className="border rounded-md overflow-hidden">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Modelo</TableHead>
                      <TableHead>Input Price</TableHead>
                      <TableHead>Output Price</TableHead>
                      <TableHead>Contexto</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    <TableRow>
                      <TableCell className="font-medium">Gemini 1.5 Flash-8b</TableCell>
                      <TableCell>$0.0375</TableCell>
                      <TableCell>$0.15</TableCell>
                      <TableCell>1M (Cheap)</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Gemini 1.5 Flash</TableCell>
                      <TableCell>$0.075</TableCell>
                      <TableCell>$0.30</TableCell>
                      <TableCell>1M</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Gemini 1.5 Pro</TableCell>
                      <TableCell>$3.50</TableCell>
                      <TableCell>$10.50</TableCell>
                      <TableCell>2M (High End)</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Gemini 2.0 Flash</TableCell>
                      <TableCell>Variable (Preview)</TableCell>
                      <TableCell>Variable</TableCell>
                      <TableCell>1M</TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </div>
              <p className="text-xs text-muted-foreground mt-2">
                * Precios aproximados basados en la documentación oficial de Google Cloud. Pueden variar por región.
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Cost Configuration */}
        <Card data-testid="cost-config-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <DollarSign className="h-5 w-5" />
              Configuración de Costos
            </CardTitle>
            <CardDescription>
              Defina los costos por millón de tokens para el cálculo de estimaciones
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <Label htmlFor="cost-input">Costo por Millón de Tokens (Input)</Label>
              <div className="flex items-center gap-2">
                <span className="text-muted-foreground">$</span>
                <Input
                  id="cost-input"
                  type="number"
                  step="0.001"
                  value={formData.cost_per_million_input}
                  onChange={(e) => handleInputChange("cost_per_million_input", parseFloat(e.target.value))}
                  className="font-mono"
                  data-testid="cost-input-field"
                />
                <span className="text-muted-foreground">USD</span>
              </div>
              <p className="text-xs text-muted-foreground">
                Gemini 1.5 Flash: $0.075 | Gemini 1.5 Pro: $1.25
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="cost-output">Costo por Millón de Tokens (Output)</Label>
              <div className="flex items-center gap-2">
                <span className="text-muted-foreground">$</span>
                <Input
                  id="cost-output"
                  type="number"
                  step="0.001"
                  value={formData.cost_per_million_output}
                  onChange={(e) => handleInputChange("cost_per_million_output", parseFloat(e.target.value))}
                  className="font-mono"
                  data-testid="cost-output-field"
                />
                <span className="text-muted-foreground">USD</span>
              </div>
              <p className="text-xs text-muted-foreground">
                Gemini 1.5 Flash: $0.30 | Gemini 1.5 Pro: $5.00
              </p>
            </div>

            <div className="bg-muted/50 p-4 rounded-md">
              <div className="flex items-start gap-2">
                <Info className="h-4 w-4 text-muted-foreground mt-0.5" />
                <div className="text-sm text-muted-foreground">
                  <p className="font-medium text-foreground mb-1">Modelo Actual: Gemini 2.5 Flash</p>
                  <p>
                    Este modelo ofrece un balance óptimo entre costo y calidad para tareas de generación de texto.
                  </p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Quality Configuration */}
        <Card data-testid="quality-config-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Gauge className="h-5 w-5" />
              Parámetros de Calidad
            </CardTitle>
            <CardDescription>
              Configure los umbrales para el control de calidad
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-4">
              <Label>Umbral de Similitud para Caché: {(formData.similarity_threshold * 100).toFixed(0)}%</Label>
              <Slider
                value={[formData.similarity_threshold * 100]}
                onValueChange={(value) => handleInputChange("similarity_threshold", value[0] / 100)}
                max={100}
                min={50}
                step={5}
                data-testid="similarity-slider"
              />
              <p className="text-xs text-muted-foreground">
                Preguntas con similitud superior a este umbral reutilizarán respuestas existentes
              </p>
            </div>

            <Separator />

            <div className="space-y-4">
              <Label>Umbral de Calidad para Aprobación: {formData.quality_threshold.toFixed(1)}</Label>
              <Slider
                value={[formData.quality_threshold]}
                onValueChange={(value) => handleInputChange("quality_threshold", value[0])}
                max={5}
                min={1}
                step={0.5}
                data-testid="quality-slider"
              />
              <p className="text-xs text-muted-foreground">
                Respuestas con calificación igual o superior se marcan como aprobadas para few-shot learning
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Processing Configuration */}
        <Card className="lg:col-span-2" data-testid="processing-config-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="h-5 w-5" />
              Parámetros de Procesamiento
            </CardTitle>
            <CardDescription>
              Configure el comportamiento del ciclo iterativo
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <Label htmlFor="max-iterations">Máximo de Iteraciones</Label>
                <Input
                  id="max-iterations"
                  type="number"
                  min={1}
                  max={10}
                  value={formData.max_iterations}
                  onChange={(e) => handleInputChange("max_iterations", parseInt(e.target.value))}
                  data-testid="max-iterations-field"
                />
                <p className="text-xs text-muted-foreground">
                  Número máximo de ciclos de entrenamiento iterativo (recomendado: 5)
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="sample-size">Tamaño de Muestra por Iteración</Label>
                <Input
                  id="sample-size"
                  type="number"
                  min={5}
                  max={50}
                  value={formData.sample_size_per_iteration}
                  onChange={(e) => handleInputChange("sample_size_per_iteration", parseInt(e.target.value))}
                  data-testid="sample-size-field"
                />
                <p className="text-xs text-muted-foreground">
                  Cantidad de preguntas a procesar en cada iteración de validación
                </p>
              </div>
            </div>

            <div className="mt-6 bg-muted/50 p-4 rounded-md">
              <h4 className="font-medium mb-2">Flujo de Iteraciones</h4>
              <ol className="list-decimal list-inside space-y-1 text-sm text-muted-foreground">
                <li>Selección inteligente de muestra representativa de preguntas</li>
                <li>Generación de respuestas usando RAG y ejemplos aprobados anteriores</li>
                <li>Revisión y calificación humana (0-5)</li>
                <li>Incorporación de respuestas aprobadas al contexto de few-shot learning</li>
                <li>Repetir hasta alcanzar calidad deseada o máximo de iteraciones</li>
              </ol>
            </div>
          </CardContent>
        </Card>

        {/* Reset System Card */}
        <Card className="lg:col-span-2 border-destructive/30" data-testid="reset-system-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-destructive">
              <RotateCcw className="h-5 w-5" />
              Reiniciar Sistema
            </CardTitle>
            <CardDescription>
              Elimine todos los datos y comience un nuevo proceso desde cero
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-start gap-4">
              <div className="flex-1 space-y-2">
                <p className="text-sm text-muted-foreground">
                  Esta acción eliminará:
                </p>
                <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1">
                  <li>Todas las peticiones cargadas</li>
                  <li>Historial de iteraciones y calificaciones</li>
                  <li>Progreso actual del procesamiento</li>
                </ul>
                <p className="text-sm text-muted-foreground mt-2">
                  <strong>No se eliminará:</strong> Los documentos de la base de conocimiento ni la configuración.
                </p>
              </div>
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button
                    variant="destructive"
                    className="flex-shrink-0"
                    data-testid="reset-system-btn"
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Reiniciar y Borrar Datos
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>¿Está seguro de reiniciar el sistema?</AlertDialogTitle>
                    <AlertDialogDescription>
                      Esta acción eliminará todas las peticiones, iteraciones y el progreso actual.
                      Los documentos de la base de conocimiento se mantendrán intactos.
                      <br /><br />
                      Después de reiniciar, podrá cargar un nuevo archivo Excel desde la sección "Ingesta de Datos".
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancelar</AlertDialogCancel>
                    <AlertDialogAction
                      onClick={handleReset}
                      className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                    >
                      Sí, Reiniciar Sistema
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
