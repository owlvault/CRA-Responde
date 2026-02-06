import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { Layout } from "@/components/Layout";
import { DashboardPage } from "@/pages/DashboardPage";
import { IngestaPage } from "@/pages/IngestaPage";
import { IteracionesPage } from "@/pages/IteracionesPage";
import { ConocimientoPage } from "@/pages/ConocimientoPage";
import { ConfiguracionPage } from "@/pages/ConfiguracionPage";
import { ResultadosPage } from "@/pages/ResultadosPage";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/ingesta" element={<IngestaPage />} />
            <Route path="/iteraciones" element={<IteracionesPage />} />
            <Route path="/conocimiento" element={<ConocimientoPage />} />
            <Route path="/configuracion" element={<ConfiguracionPage />} />
            <Route path="/resultados" element={<ResultadosPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
      <Toaster position="top-right" richColors />
    </div>
  );
}

export default App;
