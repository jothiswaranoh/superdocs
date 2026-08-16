import React, { useState, useEffect } from 'react';
import { FileText, X, Download, ExternalLink, ZoomIn, ZoomOut, RotateCcw, ChevronLeft, ChevronRight, Eye, Loader2, AlertTriangle } from 'lucide-react';
import { Button } from './button';
import { Badge } from './badge';
import { apiClient } from '../../services/api';

interface PdfViewerModalProps {
  isOpen: boolean;
  onClose: () => void;
  documentName?: string;
  docId?: string;
  pdfBlobUrl?: string;
  initialPage?: number;
}

export const PdfViewerModal: React.FC<PdfViewerModalProps> = ({
  isOpen,
  onClose,
  documentName = 'Document.pdf',
  docId,
  pdfBlobUrl,
  initialPage = 1,
}) => {
  const [zoom, setZoom] = useState<number>(100);
  const [currentPage, setCurrentPage] = useState<number>(initialPage);
  const [activeTab, setActiveTab] = useState<'pdf' | 'text'>('pdf');
  const [fileContentText, setFileContentText] = useState<string>('');
  const [loadingText, setLoadingText] = useState<boolean>(false);
  const [loadedBlobUrl, setLoadedBlobUrl] = useState<string | null>(null);
  const [isLoadingPdf, setIsLoadingPdf] = useState<boolean>(false);
  const [pdfError, setPdfError] = useState<string | null>(null);

  useEffect(() => {
    setCurrentPage(initialPage);
  }, [initialPage]);

  // Load document file safely via authenticated apiClient
  useEffect(() => {
    if (!isOpen) return;

    if (pdfBlobUrl) {
      setLoadedBlobUrl(pdfBlobUrl);
      setIsLoadingPdf(false);
      return;
    }

    setIsLoadingPdf(true);
    setPdfError(null);
    const token = localStorage.getItem('superdocs_auth_token') || '';

    let isMounted = true;
    let createdUrl: string | null = null;

    apiClient
      .get('/api/documents/stream-file', {
        params: {
          filename: documentName,
          doc_id: docId,
          token: token,
        },
        responseType: 'blob',
      })
      .then((response) => {
        if (!isMounted) return;
        const contentType = String(response.headers['content-type'] || 'application/pdf');
        const blob = new Blob([response.data], {
          type: contentType,
        });
        createdUrl = URL.createObjectURL(blob);
        setLoadedBlobUrl(createdUrl);
        setIsLoadingPdf(false);

        // Extract plain text snippet if text/markdown
        const isTextDoc = documentName.toLowerCase().endsWith('.txt') || documentName.toLowerCase().endsWith('.md');
        if (isTextDoc) {
          const reader = new FileReader();
          reader.onload = () => {
            if (isMounted) setFileContentText(reader.result as string);
          };
          reader.readAsText(blob);
        }
      })
      .catch((err) => {
        if (!isMounted) return;
        console.error('Failed to load PDF file:', err);
        setPdfError(err.response?.data?.detail || err.message || 'Failed to stream PDF document.');
        setIsLoadingPdf(false);
      });

    return () => {
      isMounted = false;
      if (createdUrl && createdUrl.startsWith('blob:')) {
        URL.revokeObjectURL(createdUrl);
      }
    };
  }, [isOpen, documentName, docId, pdfBlobUrl]);

  // Reset extracted text state when opening a new document
  useEffect(() => {
    if (isOpen) {
      setFileContentText('');
      setLoadingText(false);
    }
  }, [isOpen, documentName, docId]);

  // Fetch text view if user switches to Extracted Text tab
  useEffect(() => {
    if (isOpen && activeTab === 'text' && !fileContentText) {
      setLoadingText(true);
      const token = localStorage.getItem('superdocs_auth_token') || '';
      apiClient
        .get('/api/documents/extracted-text', {
          params: { filename: documentName, doc_id: docId, token },
          responseType: 'text',
        })
        .then((res) => {
          setFileContentText(typeof res.data === 'string' ? res.data : JSON.stringify(res.data, null, 2));
          setLoadingText(false);
        })
        .catch(() => {
          setFileContentText('Extracted text not available for this document.');
          setLoadingText(false);
        });
    }
  }, [isOpen, activeTab, documentName, docId, fileContentText]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-3 md:p-6 animate-in fade-in duration-200">
      <div className="bg-slate-900 border border-slate-700/70 rounded-2xl shadow-2xl w-full max-w-5xl h-[88vh] flex flex-col overflow-hidden text-slate-100">
        {/* Header Toolbar */}
        <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 border-b border-slate-800 bg-slate-950/70">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="p-2 rounded-lg bg-indigo-500/10 border border-indigo-500/30 text-indigo-400">
              <FileText className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h2 className="text-sm md:text-base font-bold text-white truncate max-w-xs md:max-w-md font-heading">
                  {documentName}
                </h2>
                <Badge variant="purple" className="text-[10px] font-mono shrink-0">
                  PDF Previewer
                </Badge>
              </div>
              <p className="text-[11px] text-slate-400 flex items-center gap-2">
                <span>Page {currentPage}</span>
                <span>•</span>
                <span>Zoom {zoom}%</span>
              </p>
            </div>
          </div>

          {/* Center View Switcher */}
          <div className="flex items-center gap-1 bg-slate-900/90 p-1 rounded-lg border border-slate-800 text-xs">
            <button
              type="button"
              onClick={() => setActiveTab('pdf')}
              className={`px-3 py-1 rounded-md font-semibold transition-all flex items-center gap-1.5 ${
                activeTab === 'pdf' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              <Eye className="w-3.5 h-3.5" /> PDF Document
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('text')}
              className={`px-3 py-1 rounded-md font-semibold transition-all flex items-center gap-1.5 ${
                activeTab === 'text' ? 'bg-indigo-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
              }`}
            >
              <FileText className="w-3.5 h-3.5" /> Extracted Text
            </button>
          </div>

          {/* Right Action Controls */}
          <div className="flex items-center gap-1.5 flex-wrap">
            {activeTab === 'pdf' && (
              <>
                <div className="hidden sm:flex items-center gap-1 bg-slate-900 p-1 rounded-lg border border-slate-800 mr-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                    className="h-7 w-7 p-0 text-slate-300 hover:bg-slate-800"
                    title="Previous Page"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </Button>
                  <span className="text-xs px-2 font-mono text-slate-300">Pg {currentPage}</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setCurrentPage(currentPage + 1)}
                    className="h-7 w-7 p-0 text-slate-300 hover:bg-slate-800"
                    title="Next Page"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </Button>
                </div>

                <div className="hidden md:flex items-center gap-1 bg-slate-900 p-1 rounded-lg border border-slate-800 mr-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setZoom(Math.max(50, zoom - 15))}
                    className="h-7 w-7 p-0 text-slate-300 hover:bg-slate-800"
                    title="Zoom Out"
                  >
                    <ZoomOut className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setZoom(100)}
                    className="h-7 px-1.5 text-[11px] font-mono text-slate-300 hover:bg-slate-800"
                    title="Reset Zoom"
                  >
                    <RotateCcw className="w-3 h-3 mr-1" />
                    {zoom}%
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setZoom(Math.min(200, zoom + 15))}
                    className="h-7 w-7 p-0 text-slate-300 hover:bg-slate-800"
                    title="Zoom In"
                  >
                    <ZoomIn className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </>
            )}

            {loadedBlobUrl && (
              <a
                href={loadedBlobUrl}
                download={documentName}
                className="inline-flex items-center justify-center h-8 px-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition-colors border border-slate-700 gap-1.5"
                title="Download PDF"
              >
                <Download className="w-3.5 h-3.5 text-indigo-400" />
                <span className="hidden sm:inline">Download</span>
              </a>
            )}

            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
              className="h-8 w-8 p-0 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </div>

        {/* Viewport Content */}
        <div className="flex-1 bg-slate-950 relative overflow-hidden flex items-center justify-center p-2">
          {isLoadingPdf ? (
            <div className="flex flex-col items-center justify-center space-y-3 text-slate-400">
              <Loader2 className="w-8 h-8 animate-spin text-indigo-400" />
              <p className="text-xs font-medium">Authenticating & streaming PDF document...</p>
            </div>
          ) : pdfError ? (
            <div className="p-8 text-center space-y-3 max-w-md">
              <AlertTriangle className="w-10 h-10 text-amber-400 mx-auto" />
              <h3 className="text-sm font-bold text-slate-200">Unable to View PDF Directly</h3>
              <p className="text-xs text-slate-400">{pdfError}</p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setActiveTab('text')}
                className="text-xs border-slate-700"
              >
                Switch to Extracted Text View
              </Button>
            </div>
          ) : activeTab === 'pdf' ? (
            <div
              className="w-full h-full flex items-center justify-center transition-all duration-200"
              style={{ transform: `scale(${zoom / 100})`, transformOrigin: 'top center' }}
            >
              {loadedBlobUrl ? (
                <object
                  data={`${loadedBlobUrl}#page=${currentPage}`}
                  type="application/pdf"
                  className="w-full h-full rounded-xl border border-slate-800 bg-slate-900"
                >
                  <iframe
                    src={`${loadedBlobUrl}#page=${currentPage}`}
                    title={documentName}
                    className="w-full h-full rounded-xl border border-slate-800"
                  >
                    <div className="p-8 text-center space-y-4">
                      <FileText className="w-12 h-12 text-slate-500 mx-auto" />
                      <p className="text-slate-300 font-semibold">Your browser does not support embedded PDFs.</p>
                      <a
                        href={loadedBlobUrl}
                        download={documentName}
                        className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-xs"
                      >
                        <Download className="w-4 h-4" /> Download PDF File
                      </a>
                    </div>
                  </iframe>
                </object>
              ) : (
                <div className="text-center p-8 text-slate-400">No PDF stream URL available.</div>
              )}
            </div>
          ) : (
            <div className="w-full h-full p-6 overflow-y-auto font-mono text-xs text-slate-300 leading-relaxed bg-slate-900/90 rounded-xl border border-slate-800">
              {loadingText ? (
                <div className="flex items-center justify-center h-full text-slate-400">Loading extracted text...</div>
              ) : (
                <pre className="whitespace-pre-wrap font-sans text-sm text-slate-200">{fileContentText || 'No text content available.'}</pre>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
