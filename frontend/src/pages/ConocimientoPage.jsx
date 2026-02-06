import { useState, useEffect } from "react";
import { getDocuments, uploadDocument, deleteDocument } from "@/lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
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
  const [selectedFile, setSelectedFile] = useState(null);
  const [docType, setDocType] = useState("methodology");

  const fetchDocuments = async () => {
    try {
      const response = await getDocuments();
      setDocuments(response.data);
    } catch (error) {
      toast.error("Error al cargar documentos");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      toast.error("Seleccione un archivo primero");
      return;
    }

    setUploading(true);
    try {
      const response = await uploadDocument(selectedFile, docType);
      toast.success(`Documento agregado: ${response.data.chunks_created} fragmentos indexados`);
      setSelectedFile(null);
      fetchDocuments();
    } catch (error) {
      toast.error("Error al cargar documento");
    } finally {
      setUploading(false);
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

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="conocimiento-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-heading font-bold text-foreground">
          Base de Conocimiento
        </h1>
        <p className="text-muted-foreground mt-1">
          Gestione los documentos que alimentan el sistema RAG
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Card */}
        <Card data-testid="upload-document-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="h-5 w-5" />
              Agregar Documento
            </CardTitle>
            <CardDescription>
              Cargue documentos para expandir la base de conocimiento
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

            <div className="space-y-2">
              <Label htmlFor="doc-file">Archivo</Label>
              <Input
                id="doc-file"
                type="file"
                accept=".txt,.md,.pdf,.docx"
                onChange={handleFileSelect}
                className="cursor-pointer"
                data-testid="doc-file-input"
              />
              {selectedFile && (
                <p className="text-sm text-muted-foreground">
                  Seleccionado: {selectedFile.name}
                </p>
              )}
            </div>

            <Button
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
              className="w-full"
              data-testid="upload-document-btn"
            >
              {uploading ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Procesando...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 mr-2" />
                  Cargar Documento
                </>
              )}
            </Button>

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
              <Button
                variant="outline"
                size="sm"
                onClick={fetchDocuments}
                data-testid="refresh-documents-btn"
              >
                <RefreshCw className="h-4 w-4" />
              </Button>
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
              <div className="space-y-3">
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
                              ¿Está seguro de eliminar "{doc.name}"? Esta acción no se puede deshacer.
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
