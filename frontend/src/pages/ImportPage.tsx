import * as React from 'react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { UploadCloud, FileText, CheckCircle2, AlertCircle, Loader2, X, Eye, Download } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { useUpload } from '../hooks/useUpload';
import { apiService } from '../services/api';
import { formatBytes } from '../components/ui/utils';

interface UploadQueueItem {
  id: string;
  file: File;
  status: 'pending' | 'uploading' | 'completed' | 'error';
  progress: number;
  jobId?: string;
  docId?: string;
  error?: string;
}

export function ImportPage() {
  const [queue, setQueue] = useState<UploadQueueItem[]>([]);
  const uploadMutation = useUpload();

  const handleFileDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      addFilesToQueue(Array.from(e.dataTransfer.files));
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      addFilesToQueue(Array.from(e.target.files));
    }
  };

  const addFilesToQueue = (files: File[]) => {
    const newItems: UploadQueueItem[] = files.map((file) => ({
      id: Math.random().toString(36).substring(7),
      file,
      status: 'pending',
      progress: 0,
    }));
    setQueue((prev) => [...prev, ...newItems]);
  };

  const startUpload = async (item: UploadQueueItem) => {
    setQueue((prev) =>
      prev.map((i) => (i.id === item.id ? { ...i, status: 'uploading', progress: 5 } : i))
    );

    try {
      const res = await uploadMutation.mutateAsync({
        file: item.file,
        onProgress: (percent) => {
          setQueue((prev) =>
            prev.map((i) => (i.id === item.id ? { ...i, progress: percent } : i))
          );
        },
      });

      const docId = `doc-${res.data.job_id}`;

      setQueue((prev) =>
        prev.map((i) =>
          i.id === item.id
            ? { ...i, status: 'completed', progress: 100, jobId: res.data.job_id, docId }
            : i
        )
      );
    } catch (err: any) {
      setQueue((prev) =>
        prev.map((i) =>
          i.id === item.id
            ? { ...i, status: 'error', progress: 0, error: err.message || 'Upload failed' }
            : i
        )
      );
    }
  };

  const processAll = () => {
    queue.filter((i) => i.status === 'pending').forEach(startUpload);
  };

  const removeItem = (id: string) => {
    setQueue((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white font-heading">Import Real Documents</h1>
          <p className="text-sm text-slate-400">
            Upload actual files from your computer. Uploaded files are saved to the backend disk (`uploads/`) and indexed in the Document Library.
          </p>
        </div>
        <Link to="/documents">
          <Button variant="outline" size="sm">
            <Eye className="w-4 h-4 text-indigo-400" /> View Document Library
          </Button>
        </Link>
      </div>

      {/* Drag & Drop Card */}
      <Card className="glass-panel border-dashed border-2 border-slate-700/80 hover:border-indigo-500/60 transition-colors">
        <CardContent className="pt-6">
          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleFileDrop}
            className="flex flex-col items-center justify-center p-8 text-center cursor-pointer group"
          >
            <div className="w-16 h-16 rounded-2xl bg-indigo-600/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400 group-hover:scale-110 transition-transform mb-4 shadow-lg shadow-indigo-500/10">
              <UploadCloud className="w-8 h-8" />
            </div>
            <h3 className="text-base font-semibold text-white mb-1">
              Drag & Drop your real files here
            </h3>
            <p className="text-xs text-slate-400 max-w-md mb-4">
              Upload PDF, Markdown (.md), Text (.txt), DOCX, JSON, or code files. Files will be physically uploaded and saved.
            </p>

            <label>
              <Input
                type="file"
                multiple
                className="hidden"
                onChange={handleFileSelect}
              />
              <Button variant="gradient" size="sm" className="pointer-events-none">
                Select Files From Disk
              </Button>
            </label>
          </div>
        </CardContent>
      </Card>

      {/* Upload Queue List */}
      {queue.length > 0 && (
        <Card className="glass-panel">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-base">File Upload Queue ({queue.length})</CardTitle>
              <CardDescription>Files queued for posting to POST /api/upload</CardDescription>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={() => setQueue([])}>
                Clear Queue
              </Button>
              <Button
                variant="gradient"
                size="sm"
                onClick={processAll}
                disabled={!queue.some((i) => i.status === 'pending')}
              >
                Upload All Files
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            {queue.map((item) => (
              <div
                key={item.id}
                className="p-3.5 rounded-lg bg-slate-900/80 border border-slate-800 flex flex-col gap-2"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="p-2 rounded-lg bg-slate-800 text-indigo-400">
                      <FileText className="w-5 h-5 flex-shrink-0" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-slate-200 truncate">{item.file.name}</p>
                      <p className="text-xs text-slate-400">
                        {formatBytes(item.file.size)} • {item.file.type || 'File'}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    {item.status === 'pending' && (
                      <Button variant="secondary" size="sm" onClick={() => startUpload(item)}>
                        Upload Now
                      </Button>
                    )}
                    {item.status === 'uploading' && (
                      <Badge variant="warning" className="flex items-center gap-1">
                        <Loader2 className="w-3 h-3 animate-spin" /> {item.progress}%
                      </Badge>
                    )}
                    {item.status === 'completed' && (
                      <div className="flex items-center gap-2">
                        <Badge variant="success" className="flex items-center gap-1">
                          <CheckCircle2 className="w-3 h-3" /> Saved ({item.jobId})
                        </Badge>
                        {item.docId && (
                          <a
                            href={apiService.getDownloadUrl(item.docId)}
                            target="_blank"
                            rel="noreferrer"
                            download
                          >
                            <Button variant="ghost" size="icon" className="w-8 h-8 text-indigo-400">
                              <Download className="w-4 h-4" />
                            </Button>
                          </a>
                        )}
                      </div>
                    )}
                    {item.status === 'error' && (
                      <Badge variant="outline" className="text-rose-400 border-rose-500/30">
                        <AlertCircle className="w-3 h-3 mr-1" /> {item.error || 'Error'}
                      </Badge>
                    )}

                    <Button variant="ghost" size="icon" onClick={() => removeItem(item.id)}>
                      <X className="w-4 h-4 text-slate-400" />
                    </Button>
                  </div>
                </div>

                {item.status === 'uploading' && <Progress value={item.progress} className="h-1.5" />}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
