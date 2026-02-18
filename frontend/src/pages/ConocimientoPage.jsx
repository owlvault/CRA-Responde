import { useState, useEffect, useCallback } from "react";
import { getDocuments, uploadMultipleDocuments, deleteDocument, getDocumentsStatus, clearAllDocuments } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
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
  BookOpen,
  Upload,
  FileText,
  Scale,
  GraduationCap,
  Trash2,
  RefreshCw,
  Database,
  AlertCircle,
  Files,
  CheckCircle2,
  XCircle,
  File,
  AlertTriangle,
} from "lucide-react";

const docTypeConfig = {
  methodology: { label: "Metodología Tarifaria", icon: FileText, color: "bg-blue-100 text-blue-700" },
  legal: { label: "Régimen Jurídico", icon: Scale, color: "bg-purple-100 text-purple-700" },
  training: { label: "Ejemplos de Entrenamiento", icon: GraduationCap, color: "bg-teal-100 text-teal-700" },
};

export const ConocimientoPage = () => {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [docType, setDocType] = useState("methodology");
  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadResults, setUploadResults] = useState(null);
  const [docStatus, setDocStatus] = useState(null);
  const [clearingDocs, setClearingDocs] = useState(false);

  const fetchDocuments = async () => {
    try {
      const [docsResponse, statusResponse] = await Promise.all([
        getDocuments(),
        getDocumentsStatus()
      ]);
      setDocuments(docsResponse.data);
      setDocStatus(statusResponse.data);
    } catch (error) {
      toast.error("Error al cargar documentos");
    } finally {
      setLoading(false);
    }
  };

  const handleClearAllDocuments = async () => {
    setClearingDocs(true);
    try {
      await clearAllDocuments();
      toast.success("Todos los documentos han sido eliminados");
      fetchDocuments();
    } catch (error) {
      toast.error("Error al eliminar documentos");
    } finally {
      setClearingDocs(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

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

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const files = Array.from(e.dataTransfer.files);
      const validFiles = files.filter(f =>
        f.name.match(/\.(txt|md|pdf|docx|doc)$/i)
      );

      if (validFiles.length < files.length) {
        toast.warning(`${files.length - validFiles.length} archivo(s) ignorado(s) por formato no soportado`);
      }

      if (validFiles.length > 0) {
        setSelectedFiles(prev => [...prev, ...validFiles]);
        setUploadResults(null);
      }
    }
  }, []);

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      const files = Array.from(e.target.files);
      setSelectedFiles(prev => [...prev, ...files]);
      setUploadResults(null);
    }
  };

  const removeFile = (index) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
  };

  const clearFiles = () => {
    setSelectedFiles([]);
    setUploadResults(null);
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      toast.error("Seleccione al menos un archivo");
      return;
    }

    setUploading(true);
    setUploadProgress(10);

    try {
      // Simulate progress
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 10, 90));
      }, 500);

      const response = await uploadMultipleDocuments(selectedFiles, docType);

      clearInterval(progressInterval);
      setUploadProgress(100);

      setUploadResults(response.data);

      const successCount = response.data.documents?.length || 0;
      const errorCount = response.data.errors?.length || 0;

      if (successCount > 0 && errorCount === 0) {
        toast.success(`${successCount} documento(s) agregado(s) - ${response.data.total_chunks} fragmentos indexados`);
      } else if (successCount > 0 && errorCount > 0) {
        toast.warning(`${successCount} documento(s) agregado(s), ${errorCount} con errores`);
      } else {
        toast.error("No se pudieron procesar los documentos");
      }

      setSelectedFiles([]);
      fetchDocuments();

    } catch (error) {
      toast.error("Error al cargar documentos");
      console.error(error);
    } finally {
      setUploading(false);
      setTimeout(() => setUploadProgress(0), 1000);
    }
  };

  const handleDelete = async (docId) => {
    try {
      await deleteDocument(docId);
      toast.success("Documento eliminado");
      fetchDocuments();
    } catch (error) {
      toast.error("Error al eliminar documento");
    }
  };

  // Calculate total chunks
  const totalChunks = documents.reduce((acc, doc) => acc + (doc.chunks_count || 0), 0);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="conocimiento-page">
      {/* Alert for corrupted documents */}
      {docStatus?.needs_reupload && (
        <Alert variant="destructive" className="border-orange-500 bg-orange-50">
          <AlertTriangle className="h-5 w-5 text-orange-600" />
          <AlertTitle className="text-orange-800">Documentos requieren re-carga</AlertTitle>
          <AlertDescription className="text-orange-700">
            <p className="mb-2">
              Se detectaron {docStatus.corrupted_documents?.length || 0} documentos con contenido
              que no pudo ser procesado correctamente. El motor de respuestas no funcionará
              correctamente hasta que se vuelvan a cargar los documentos.
            </p>
            <p className="mb-3 text-sm">
              <strong>Solución:</strong> Elimine todos los documentos actuales y vuelva a subir
              los archivos PDF originales.
            </p>
            <AlertDialog>
              <AlertDialogTrigger asChild>
                <Button variant="outline" size="sm" className="border-orange-600 text-orange-700 hover:bg-orange-100">
                  <Trash2 className="h-4 w-4 mr-2" />
                  Limpiar y volver a cargar
                </Button>
              </AlertDialogTrigger>
              <AlertDialogContent>
                <AlertDialogHeader>
                  <AlertDialogTitle>¿Eliminar todos los documentos?</AlertDialogTitle>
                  <AlertDialogDescription>
                    Esta acción eliminará todos los documentos actuales de la base de conocimiento.
                    Después deberá volver a subir los archivos PDF originales para que el sistema
                    funcione correctamente.
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel>Cancelar</AlertDialogCancel>
                  <AlertDialogAction onClick={handleClearAllDocuments} disabled={clearingDocs}>
                    {clearingDocs ? "Eliminando..." : "Eliminar todo"}
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          </AlertDescription>
        </Alert>
      )}

      {/* Knowledge base status */}
      {docStatus && !docStatus.needs_reupload && (
        <Alert className={docStatus.status === 'healthy' ? 'border-green-500 bg-green-50' : 'border-yellow-500 bg-yellow-50'}>
          {docStatus.status === 'healthy' ? (
            <CheckCircle2 className="h-5 w-5 text-green-600" />
          ) : (
            <AlertCircle className="h-5 w-5 text-yellow-600" />
          )}
          <AlertTitle className={docStatus.status === 'healthy' ? 'text-green-800' : 'text-yellow-800'}>
            {docStatus.status === 'healthy' ? 'Base de conocimiento activa' : 'Base de conocimiento vacía'}
          </AlertTitle>
          <AlertDescription className={docStatus.status === 'healthy' ? 'text-green-700' : 'text-yellow-700'}>
            {docStatus.status === 'healthy'
              ? `${docStatus.total_chunks_in_memory} fragmentos disponibles para el motor RAG.`
              : 'Suba documentos para habilitar el motor de respuestas.'}
          </AlertDescription>
        </Alert>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-heading font-bold text-foreground">
            Base de Conocimiento
          </h1>
          <p className="text-muted-foreground mt-1">
            Gestione los documentos que alimentan el sistema RAG
          </p>
        </div>
        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className="text-sm text-muted-foreground">Total indexado</p>
            <p className="text-lg font-bold">{documents.length} docs · {docStatus?.total_chunks_in_memory || totalChunks} fragmentos</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Card - Multiple Files */}
        <Card className="lg:col-span-1" data-testid="upload-document-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Files className="h-5 w-5" />
              Cargar Documentos
            </CardTitle>
            <CardDescription>
              Arrastre múltiples archivos o selecciónelos
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="doc-type">Tipo de Documento</Label>
              <Select value={docType} onValueChange={setDocType}>
                <SelectTrigger id="doc-type" data-testid="doc-type-select">
                  <SelectValue placeholder="Seleccione tipo" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="methodology">Metodología Tarifaria</SelectItem>
                  <SelectItem value="legal">Régimen Jurídico</SelectItem>
                  <SelectItem value="training">Ejemplos de Entrenamiento</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Drop Zone */}
            <div
              className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-all ${dragActive
                ? 'border-primary bg-primary/5'
                : 'border-muted-foreground/25 hover:border-primary/50'
                }`}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              onClick={() => document.getElementById('multi-file-input').click()}
              data-testid="drop-zone"
            >
              <input
                id="multi-file-input"
                type="file"
                multiple
                accept=".txt,.md,.pdf,.docx,.doc"
                onChange={handleFileSelect}
                className="hidden"
              />
              <Upload className="h-8 w-8 mx-auto text-muted-foreground mb-2" />
              <p className="text-sm font-medium">
                Arrastre archivos aquí
              </p>
              <p className="text-xs text-muted-foreground mt-1">
                o haga clic para seleccionar
              </p>
              <p className="text-xs text-muted-foreground mt-2">
                Formatos: .txt, .md, .pdf, .docx
              </p>
            </div>

            {/* Selected Files List */}
            {selectedFiles.length > 0 && (
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label>{selectedFiles.length} archivo(s) seleccionado(s)</Label>
                  <Button variant="ghost" size="sm" onClick={clearFiles}>
                    Limpiar
                  </Button>
                </div>
                <ScrollArea className="h-32 rounded-md border p-2">
                  <div className="space-y-1">
                    {selectedFiles.map((file, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between text-sm p-1 rounded hover:bg-muted"
                      >
                        <div className="flex items-center gap-2 truncate">
                          <File className="h-4 w-4 text-muted-foreground flex-shrink-0" />
                          <span className="truncate">{file.name}</span>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-6 w-6 flex-shrink-0"
                          onClick={(e) => { e.stopPropagation(); removeFile(index); }}
                        >
                          <XCircle className="h-4 w-4 text-muted-foreground" />
                        </Button>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              </div>
            )}

            {/* Upload Progress */}
            {uploading && (
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Procesando documentos...</span>
                  <span>{uploadProgress}%</span>
                </div>
                <Progress value={uploadProgress} className="h-2" />
              </div>
            )}

            {/* Upload Button */}
            <Button
              onClick={handleUpload}
              disabled={selectedFiles.length === 0 || uploading}
              className="w-full"
              data-testid="upload-documents-btn"
            >
              {uploading ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Procesando...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 mr-2" />
                  Cargar {selectedFiles.length > 0 ? `${selectedFiles.length} Documento(s)` : 'Documentos'}
                </>
              )}
            </Button>

            {/* Upload Results */}
            {uploadResults && (
              <div className={`p-3 rounded-md text-sm ${uploadResults.errors?.length
                ? 'bg-amber-50 border border-amber-200'
                : 'bg-teal-50 border border-teal-200'
                }`}>
                <div className="flex items-center gap-2 mb-2">
                  {uploadResults.errors?.length ? (
                    <AlertCircle className="h-4 w-4 text-amber-600" />
                  ) : (
                    <CheckCircle2 className="h-4 w-4 text-teal-600" />
                  )}
                  <span className="font-medium">
                    {uploadResults.total_documents} documento(s) procesado(s)
                  </span>
                </div>
                <p className="text-muted-foreground">
                  {uploadResults.total_chunks} fragmentos indexados
                </p>
                {uploadResults.errors?.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-amber-200">
                    <p className="text-amber-700 font-medium">Errores:</p>
                    {uploadResults.errors.map((err, i) => (
                      <p key={i} className="text-amber-600 text-xs">
                        • {err.filename}: {err.error}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="pt-4 border-t">
              <div className="flex items-start gap-2 text-sm">
                <AlertCircle className="h-4 w-4 text-amber-600 mt-0.5" />
                <p className="text-muted-foreground">
                  Los documentos se fragmentan automáticamente y se indexan en la base vectorial para búsqueda semántica.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Documents List */}
        <Card className="lg:col-span-2" data-testid="documents-list-card">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5" />
                  Documentos Indexados
                </CardTitle>
                <CardDescription>
                  {documents.length} documentos en la base de conocimiento
                </CardDescription>
              </div>
              <div className="flex gap-2">
                <AlertDialog>
                  <AlertDialogTrigger asChild>
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-destructive hover:text-destructive border-destructive/20 hover:border-destructive/50 hover:bg-destructive/10"
                    >
                      <Trash2 className="h-4 w-4 mr-2" />
                      Eliminar Todo
                    </Button>
                  </AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>¿Eliminar TODOS los documentos?</AlertDialogTitle>
                      <AlertDialogDescription>
                        Esta acción eliminará permanentemente todos los documentos de la base de conocimiento
                        y limpiará la base de datos vectorial. Esta acción no se puede deshacer.
                      </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                      <AlertDialogCancel>Cancelar</AlertDialogCancel>
                      <AlertDialogAction
                        onClick={handleClearAllDocuments}
                        disabled={clearingDocs}
                        className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                      >
                        {clearingDocs ? "Eliminando..." : "Eliminar Todo"}
                      </AlertDialogAction>
                    </AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={fetchDocuments}
                  data-testid="refresh-documents-btn"
                >
                  <RefreshCw className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            {documents.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground">
                <Database className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>No hay documentos cargados</p>
                <p className="text-sm">
                  Agregue documentos para habilitar el sistema RAG
                </p>
              </div>
            ) : (
              <ScrollArea className="h-[400px]">
                <div className="space-y-3 pr-4">
                  {documents.map((doc) => {
                    const config = docTypeConfig[doc.doc_type] || docTypeConfig.methodology;
                    const DocIcon = config.icon;

                    return (
                      <div
                        key={doc.id}
                        className="flex items-center justify-between p-4 border rounded-md hover:bg-muted/50 transition-colors"
                        data-testid={`document-${doc.id}`}
                      >
                        <div className="flex items-center gap-4">
                          <div className={`p-2 rounded-md ${config.color}`}>
                            <DocIcon className="h-5 w-5" />
                          </div>
                          <div>
                            <p className="font-medium">{doc.name}</p>
                            <div className="flex items-center gap-2 mt-1">
                              <Badge variant="outline" className={config.color}>
                                {config.label}
                              </Badge>
                              <span className="text-sm text-muted-foreground">
                                {doc.chunks_count} fragmentos
                              </span>
                            </div>
                          </div>
                        </div>
                        <AlertDialog>
                          <AlertDialogTrigger asChild>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="text-destructive hover:text-destructive"
                              data-testid={`delete-doc-${doc.id}`}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </AlertDialogTrigger>
                          <AlertDialogContent>
                            <AlertDialogHeader>
                              <AlertDialogTitle>Eliminar Documento</AlertDialogTitle>
                              <AlertDialogDescription>
                                ¿Está seguro de eliminar "{doc.name}"? Esta acción no se puede deshacer y eliminará {doc.chunks_count} fragmentos de la base de conocimiento.
                              </AlertDialogDescription>
                            </AlertDialogHeader>
                            <AlertDialogFooter>
                              <AlertDialogCancel>Cancelar</AlertDialogCancel>
                              <AlertDialogAction
                                onClick={() => handleDelete(doc.id)}
                                className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                              >
                                Eliminar
                              </AlertDialogAction>
                            </AlertDialogFooter>
                          </AlertDialogContent>
                        </AlertDialog>
                      </div>
                    );
                  })}
                </div>
              </ScrollArea>
            )}
          </CardContent>
        </Card>
      </div>

      {/* RAG Info */}
      <Card data-testid="rag-info-card">
        <CardHeader>
          <CardTitle>Sistema RAG (Retrieval-Augmented Generation)</CardTitle>
          <CardDescription>
            Cómo funciona la generación aumentada por recuperación
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-medium">
                  1
                </div>
                <h3 className="font-medium">Indexación</h3>
              </div>
              <p className="text-sm text-muted-foreground pl-10">
                Los documentos se fragmentan y convierten en vectores numéricos (embeddings) para búsqueda semántica.
              </p>
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-medium">
                  2
                </div>
                <h3 className="font-medium">Recuperación</h3>
              </div>
              <p className="text-sm text-muted-foreground pl-10">
                Cuando llega una pregunta, se buscan los fragmentos más relevantes usando similitud de coseno.
              </p>
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center font-medium">
                  3
                </div>
                <h3 className="font-medium">Generación</h3>
              </div>
              <p className="text-sm text-muted-foreground pl-10">
                El modelo de IA genera la respuesta usando SOLO el contexto recuperado, garantizando precisión.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
