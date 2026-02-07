import { useOffline } from "@/context/OfflineContext";
import { Wifi, WifiOff } from "lucide-react";
import { cn } from "@/lib/utils";

export const OfflineIndicator = () => {
  const { isOnline, isOfflineReady } = useOffline();

  if (isOnline) {
    return null; // Don't show anything when online
  }

  return (
    <div
      className={cn(
        "fixed bottom-4 left-4 z-50 flex items-center gap-2 rounded-full px-4 py-2 shadow-lg",
        "bg-amber-500 text-white animate-pulse"
      )}
      data-testid="offline-indicator"
    >
      <WifiOff className="h-4 w-4" />
      <span className="text-sm font-medium">
        Sin conexión {isOfflineReady ? '(modo offline activo)' : ''}
      </span>
    </div>
  );
};

export const ConnectionStatus = ({ className }) => {
  const { isOnline, isOfflineReady } = useOffline();

  return (
    <div className={cn("flex items-center gap-2 text-xs", className)}>
      {isOnline ? (
        <>
          <Wifi className="h-3 w-3 text-green-500" />
          <span className="text-muted-foreground">En línea</span>
        </>
      ) : (
        <>
          <WifiOff className="h-3 w-3 text-amber-500" />
          <span className="text-amber-600">Sin conexión</span>
        </>
      )}
    </div>
  );
};

export default OfflineIndicator;
