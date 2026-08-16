import * as React from 'react';
import { createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle2, AlertTriangle, XCircle, Info, X, ShieldAlert } from 'lucide-react';
import { Modal } from './modal';
import { Button } from './button';

export type ToastType = 'success' | 'error' | 'warning' | 'info';

export interface ToastMessage {
  id: string;
  title: string;
  description?: string;
  type: ToastType;
}

export interface ModalConfig {
  title: string;
  description: string;
  type?: ToastType;
  confirmText?: string;
  onConfirm?: () => void;
}

interface ToastContextType {
  toast: (title: string, description?: string, type?: ToastType) => void;
  showModal: (config: ModalConfig) => void;
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [modalConfig, setModalConfig] = useState<ModalConfig | null>(null);

  const toast = useCallback((title: string, description?: string, type: ToastType = 'info') => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { id, title, description, type }]);

    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const showModal = useCallback((config: ModalConfig) => {
    setModalConfig(config);
  }, []);

  const closeModal = useCallback(() => {
    setModalConfig(null);
  }, []);

  return (
    <ToastContext.Provider value={{ toast, showModal }}>
      {children}

      {/* Floating Toast Notification Container */}
      <div className="fixed top-5 right-5 z-[9999] flex flex-col gap-2.5 max-w-md w-full pointer-events-none">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start justify-between gap-3 p-4 rounded-xl border shadow-2xl backdrop-blur-md transition-all animate-in slide-in-from-top-4 duration-300 ${
              t.type === 'success'
                ? 'bg-emerald-950/90 border-emerald-500/50 text-emerald-100 shadow-emerald-950/50'
                : t.type === 'error'
                ? 'bg-rose-950/90 border-rose-500/50 text-rose-100 shadow-rose-950/50'
                : t.type === 'warning'
                ? 'bg-amber-950/90 border-amber-500/50 text-amber-100 shadow-amber-950/50'
                : 'bg-slate-900/90 border-indigo-500/50 text-slate-100 shadow-slate-950/50'
            }`}
          >
            <div className="flex items-start gap-3">
              {t.type === 'success' && <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />}
              {t.type === 'error' && <XCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />}
              {t.type === 'warning' && <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />}
              {t.type === 'info' && <Info className="w-5 h-5 text-indigo-400 shrink-0 mt-0.5" />}

              <div className="space-y-0.5">
                <h4 className="text-xs font-bold font-heading leading-tight">{t.title}</h4>
                {t.description && <p className="text-[11px] opacity-90 leading-snug">{t.description}</p>}
              </div>
            </div>

            <button
              onClick={() => removeToast(t.id)}
              className="text-slate-400 hover:text-white p-0.5 rounded-full transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>

      {/* Global Common Dialog Modal */}
      {modalConfig && (
        <Modal isOpen={true} onClose={closeModal} title={modalConfig.title}>
          <div className="space-y-4">
            <div className="flex items-start gap-3">
              {modalConfig.type === 'error' ? (
                <XCircle className="w-6 h-6 text-rose-500 shrink-0" />
              ) : modalConfig.type === 'warning' ? (
                <ShieldAlert className="w-6 h-6 text-amber-400 shrink-0" />
              ) : (
                <CheckCircle2 className="w-6 h-6 text-emerald-400 shrink-0" />
              )}
              <p className="text-sm text-slate-200 leading-relaxed font-sans">{modalConfig.description}</p>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
              <Button variant="ghost" size="sm" onClick={closeModal} className="text-xs">
                Close
              </Button>
              {modalConfig.onConfirm && (
                <Button
                  variant={modalConfig.type === 'error' ? 'destructive' : 'gradient'}
                  size="sm"
                  onClick={() => {
                    modalConfig.onConfirm?.();
                    closeModal();
                  }}
                  className="text-xs font-bold"
                >
                  {modalConfig.confirmText || 'Confirm'}
                </Button>
              )}
            </div>
          </div>
        </Modal>
      )}
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return context;
}
