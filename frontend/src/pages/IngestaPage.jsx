import { useState, useCallback } from "react";
import { uploadExcel, resetState, getState } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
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
  Upload,
  FileSpreadsheet,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Trash2,
  HelpCircle,
} from "lucide-react";

export const IngestaPage = () => {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile.name.match(/\.(xlsx|xls)$/i)) {
        setFile(droppedFile);
        setUploadResult(null);
      } else {
        toast.error("Por favor, seleccione un archivo Excel (.xlsx o .xls)");
      }
    }
  }, []);

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setUploadResult(null);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      toast.error("Por favor, seleccione un archivo primero");
      return;
    }

    setUploading(true);
    try {
      const response = await uploadExcel(file);
      setUploadResult(response.data);
      toast.success("Archivo procesado correctamente");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Error al procesar archivo");
    } finally {
      setUploading(false);
    }
  };

  const handleReset = async () => {
    try {
      await resetState();
      setFile(null);
      setUploadResult(null);
      toast.success("Sistema reiniciado correctamente");
    } catch (error) {
      toast.error("Error al reiniciar el sistema");
    }
  };

  return (
    <div className="space-y-6" data-testid="ingesta-page">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground">
            Ingesta de Datos
          </h1>
          <p className="text-muted-foreground mt-1">
            Cargue el archivo Excel con las peticiones ciudadanas
          </p>
        </div>
        <AlertDialog>
          <AlertDialogTrigger asChild>
            <Button variant="outline" className="text-destructive hover:text-destructive" data-testid="reset-btn">
              <Trash2 className="h-4 w-4 mr-2" />
              Reiniciar Sistema
            </Button>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>¿Está seguro?</AlertDialogTitle>
              <AlertDialogDescription>
                Esta acción eliminará todas las peticiones y el progreso actual. 
                Los documentos de la base de conocimiento se mantendrán.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancelar</AlertDialogCancel>
              <AlertDialogAction onClick={handleReset} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
                Reiniciar
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Card */}
        <Card className="lg:col-span-2" data-testid="upload-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-5 w-5" />
              Cargar Archivo Excel
            </CardTitle>
            <CardDescription>
              El archivo debe contener una columna con las preguntas de los ciudadanos
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Drop Zone */}
            <div
              className={`upload-zone ${dragActive ? 'dragging' : ''}`}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              onClick={() => document.getElementById('file-input').click()}
              data-testid="upload-zone"
            >
              <input
                id="file-input"
                type="file"
                accept=".xlsx,.xls"
                onChange={handleFileSelect}
                className="hidden"
              />
              <FileSpreadsheet className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
              <p className="text-lg font-medium text-foreground mb-1">
                {file ? file.name : "Arrastre su archivo aquí"}
              </p>
              <p className="text-sm text-muted-foreground">
                {file 
                  ? `${(file.size / 1024).toFixed(1)} KB`
                  : "o haga clic para seleccionar un archivo Excel (.xlsx, .xls)"
                }
              </p>
            </div>

            {/* Upload Button */}
            <Button
              onClick={handleUpload}
              disabled={!file || uploading}
              className="w-full"
              data-testid="upload-btn"
            >
              {uploading ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Procesando...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 mr-2" />
                  Procesar Archivo
                </>
              )}
            </Button>

            {/* Upload Result */}
            {uploadResult && (
              <div className="bg-teal-50 border border-teal-200 rounded-md p-4" data-testid="upload-result">
                <div className="flex items-start gap-3">
                  <CheckCircle2 className="h-5 w-5 text-teal-600 mt-0.5" />
                  <div className="space-y-2">
                    <p className="font-medium text-teal-800">
                      Archivo procesado exitosamente
                    </p>
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <span className="text-teal-600">Total de registros:</span>
                        <span className="ml-2 font-medium text-teal-800">{uploadResult.total_rows}</span>
                      </div>
                      <div>
                        <span className="text-teal-600">Preguntas únicas:</span>
                        <span className="ml-2 font-medium text-teal-800">{uploadResult.unique_petitions}</span>
                      </div>
                      <div>
                        <span className="text-teal-600">Costo estimado:</span>
                        <span className="ml-2 font-medium text-teal-800">${uploadResult.estimated_cost.toFixed(4)} USD</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Instructions Card */}
        <Card data-testid="instructions-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <HelpCircle className="h-5 w-5" />
              Instrucciones
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-3 text-sm">
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-medium">
                  1
                </span>
                <div>
                  <p className="font-medium">Formato del Archivo</p>
                  <p className="text-muted-foreground">
                    El archivo debe estar en formato Excel (.xlsx o .xls)
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-medium">
                  2
                </span>
                <div>
                  <p className="font-medium">Columna de Preguntas</p>
                  <p className="text-muted-foreground">
                    Incluya una columna llamada "Pregunta" o en la columna H
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-medium">
                  3
                </span>
                <div>
                  <p className="font-medium">Deduplicación</p>
                  <p className="text-muted-foreground">
                    El sistema identificará y eliminará preguntas duplicadas automáticamente
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xs font-medium">
                  4
                </span>
                <div>
                  <p className="font-medium">Estimación de Costos</p>
                  <p className="text-muted-foreground">
                    Se calculará una estimación inicial del costo de procesamiento
                  </p>
                </div>
              </div>
            </div>

            <div className="pt-4 border-t">
              <div className="flex items-start gap-2 text-sm">
                <AlertCircle className="h-4 w-4 text-amber-600 mt-0.5" />
                <p className="text-muted-foreground">
                  Asegúrese de cargar los documentos de la base de conocimiento antes de iniciar el procesamiento.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
