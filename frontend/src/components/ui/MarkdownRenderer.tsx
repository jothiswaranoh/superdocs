import * as React from 'react';
import { useState } from 'react';
import { Sparkles, Check, Copy, FileText, ExternalLink } from 'lucide-react';
import { PdfViewerModal } from './PdfViewerModal';

interface MarkdownRendererProps {
  content: string;
  className?: string;
  onOpenPdf?: (filename: string) => void;
}

export function MarkdownRenderer({ content, className = '', onOpenPdf }: MarkdownRendererProps) {
  const [copiedCodeIdx, setCopiedCodeIdx] = React.useState<number | null>(null);

  // Fallback PDF viewer state if onOpenPdf prop is not passed
  const [pdfViewerState, setPdfViewerState] = useState<{
    isOpen: boolean;
    documentName?: string;
  }>({ isOpen: false });

  const handleOpenDoc = (filename: string) => {
    if (onOpenPdf) {
      onOpenPdf(filename);
    } else {
      setPdfViewerState({
        isOpen: true,
        documentName: filename,
      });
    }
  };

  const handleCopy = (code: string, idx: number) => {
    navigator.clipboard.writeText(code);
    setCopiedCodeIdx(idx);
    setTimeout(() => setCopiedCodeIdx(null), 2000);
  };

  if (!content) return null;

  // Split content into blocks (code blocks vs regular markdown text)
  const blocks = content.split(/(```[\s\S]*?```)/g);

  return (
    <div className={`space-y-3 font-sans text-sm text-slate-200 leading-relaxed ${className}`}>
      {blocks.map((block, blockIdx) => {
        if (!block) return null;

        // Code block (```lang ... ```)
        if (block.startsWith('```') && block.endsWith('```')) {
          const firstLineEnd = block.indexOf('\n');
          const lang = block.slice(3, firstLineEnd).trim() || 'text';
          const code = block.slice(firstLineEnd + 1, -3).trim();

          return (
            <div key={blockIdx} className="my-3 rounded-xl border border-slate-800 bg-slate-950 overflow-hidden font-mono text-xs shadow-md">
              <div className="flex items-center justify-between px-4 py-2 bg-slate-900 border-b border-slate-800 text-slate-400">
                <span className="text-[11px] uppercase font-bold text-purple-300 tracking-wider">{lang}</span>
                <button
                  type="button"
                  onClick={() => handleCopy(code, blockIdx)}
                  className="flex items-center gap-1 text-[11px] text-slate-400 hover:text-white transition-colors"
                >
                  {copiedCodeIdx === blockIdx ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-400" /> Copied
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5 text-slate-400" /> Copy
                    </>
                  )}
                </button>
              </div>
              <pre className="p-4 overflow-x-auto text-slate-200 leading-relaxed font-mono whitespace-pre">{code}</pre>
            </div>
          );
        }

        // Regular Markdown lines
        const lines = block.split('\n');
        return (
          <React.Fragment key={blockIdx}>
            {lines.map((line, lineIdx) => {
              const trimmed = line.trim();
              if (!trimmed) return <div key={lineIdx} className="h-1" />;

              // H1 Heading (# Heading)
              if (trimmed.startsWith('# ')) {
                const title = trimmed.replace(/^#\s+/, '');
                return (
                  <h1 key={lineIdx} className="text-xl font-extrabold text-white font-heading mt-6 mb-3 border-b border-slate-800 pb-2 flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-indigo-400" />
                    {renderInlineFormatted(title, handleOpenDoc)}
                  </h1>
                );
              }

              // H2 Heading (## Heading)
              if (trimmed.startsWith('## ')) {
                const title = trimmed.replace(/^##\s+/, '');
                return (
                  <h2 key={lineIdx} className="text-lg font-bold text-indigo-300 font-heading mt-5 mb-2 border-b border-slate-800/80 pb-1">
                    {renderInlineFormatted(title, handleOpenDoc)}
                  </h2>
                );
              }

              // H3 Heading (### Heading)
              if (trimmed.startsWith('### ')) {
                const title = trimmed.replace(/^###\s+/, '');
                return (
                  <h3 key={lineIdx} className="text-base font-bold text-purple-300 font-heading mt-4 mb-2">
                    {renderInlineFormatted(title, handleOpenDoc)}
                  </h3>
                );
              }

              // H4 Heading (#### Heading)
              if (trimmed.startsWith('#### ')) {
                const title = trimmed.replace(/^####\s+/, '');
                return (
                  <h4 key={lineIdx} className="text-sm font-bold text-cyan-300 font-heading mt-3 mb-1.5 flex items-center gap-2">
                    {renderInlineFormatted(title, handleOpenDoc)}
                  </h4>
                );
              }

              // H5 Heading (##### Heading)
              if (trimmed.startsWith('##### ')) {
                const title = trimmed.replace(/^#####\s+/, '');
                return (
                  <h5 key={lineIdx} className="text-xs font-bold text-slate-300 font-heading mt-2 mb-1">
                    {renderInlineFormatted(title, handleOpenDoc)}
                  </h5>
                );
              }

              // H6 Heading (###### Heading)
              if (trimmed.startsWith('###### ')) {
                const title = trimmed.replace(/^######\s+/, '');
                return (
                  <h6 key={lineIdx} className="text-xs font-bold text-slate-400 font-heading mt-2 mb-1">
                    {renderInlineFormatted(title, handleOpenDoc)}
                  </h6>
                );
              }

              // Bullet List Item (- item, * item, • item)
              if (trimmed.startsWith('- ') || trimmed.startsWith('* ') || trimmed.startsWith('• ')) {
                const itemText = trimmed.replace(/^[-*•]\s+/, '');
                return (
                  <div key={lineIdx} className="flex items-start gap-2.5 my-1.5 pl-2 text-slate-200">
                    <span className="text-emerald-400 font-bold shrink-0 mt-0.5">•</span>
                    <span>{renderInlineFormatted(itemText, handleOpenDoc)}</span>
                  </div>
                );
              }

              // Numbered List Item (1. item)
              if (/^\d+\.\s+/.test(trimmed)) {
                const match = trimmed.match(/^(\d+)\.\s+(.*)/);
                if (match) {
                  const num = match[1];
                  const itemText = match[2];
                  return (
                    <div key={lineIdx} className="flex items-start gap-2.5 my-1.5 pl-2 text-slate-200">
                      <span className="text-indigo-400 font-bold text-xs shrink-0 mt-0.5">{num}.</span>
                      <span>{renderInlineFormatted(itemText, handleOpenDoc)}</span>
                    </div>
                  );
                }
              }

              // Blockquote (> quote)
              if (trimmed.startsWith('> ')) {
                const quoteText = trimmed.replace(/^>\s+/, '');
                return (
                  <blockquote key={lineIdx} className="my-2 border-l-4 border-indigo-500 bg-indigo-950/30 p-3 rounded-r-lg italic text-slate-300 text-xs">
                    {renderInlineFormatted(quoteText, handleOpenDoc)}
                  </blockquote>
                );
              }

              // Standard Paragraph
              return (
                <p key={lineIdx} className="my-1.5 leading-relaxed text-slate-200">
                  {renderInlineFormatted(trimmed, handleOpenDoc)}
                </p>
              );
            })}
          </React.Fragment>
        );
      })}

      {/* Embedded PDF Viewer Modal for inline document links */}
      <PdfViewerModal
        isOpen={pdfViewerState.isOpen}
        onClose={() => setPdfViewerState({ isOpen: false })}
        documentName={pdfViewerState.documentName}
      />
    </div>
  );
}

// Inline formatting helper for **bold**, *italic*, `code`, and [link](url)
function renderInlineFormatted(
  text: string,
  onOpenPdf?: (filename: string) => void
): React.ReactNode {
  if (!text) return null;

  // Split by inline code `code`
  const codeParts = text.split(/(`[^`]+`)/g);

  return codeParts.map((part: string, cIdx: number) => {
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code key={cIdx} className="px-1.5 py-0.5 rounded bg-slate-900 border border-slate-800 font-mono text-purple-300 text-xs">
          {part.slice(1, -1)}
        </code>
      );
    }

    // Split by Markdown links [label](url)
    const linkParts = part.split(/(\[[^\]]+\]\([^)]+\))/g);
    return linkParts.map((lPart: string, lIdx: number) => {
      const linkMatch = lPart.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (linkMatch) {
        const label = linkMatch[1];
        const url = linkMatch[2];

        // Check if it's a file / document link
        const cleanName = label.trim();
        const isDoc = cleanName.endsWith('.pdf') || cleanName.endsWith('.docx') || cleanName.endsWith('.txt') || cleanName.endsWith('.md') || url.includes('/documents');

        if (isDoc) {
          return (
            <button
              key={lIdx}
              type="button"
              onClick={(e) => {
                e.preventDefault();
                if (onOpenPdf) {
                  onOpenPdf(cleanName);
                }
              }}
              className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-indigo-500/15 border border-indigo-500/30 text-indigo-300 hover:text-white hover:bg-indigo-600 transition-all font-mono text-xs font-semibold my-0.5 cursor-pointer shadow-sm"
              title={`Click to view ${cleanName} in PDF viewer`}
            >
              <FileText className="w-3.5 h-3.5 text-indigo-400" />
              <span>{cleanName}</span>
            </button>
          );
        }

        return (
          <a
            key={lIdx}
            href={url}
            target="_blank"
            rel="noreferrer"
            className="text-cyan-400 hover:text-cyan-300 underline font-medium inline-flex items-center gap-0.5"
          >
            {label} <ExternalLink className="w-3 h-3 inline" />
          </a>
        );
      }

      // Split by **bold**
      const boldParts = lPart.split(/(\*\*[^*]+\*\*)/g);
      return boldParts.map((bPart: string, bIdx: number) => {
        if (bPart.startsWith('**') && bPart.endsWith('**')) {
          return (
            <strong key={bIdx} className="font-bold text-white">
              {bPart.slice(2, -2)}
            </strong>
          );
        }

        // Split by *italic*
        const italicParts = bPart.split(/(\*[^*]+\*)/g);
        return italicParts.map((iPart: string, iIdx: number) => {
          if (iPart.startsWith('*') && iPart.endsWith('*')) {
            return (
              <em key={iIdx} className="italic text-slate-300">
                {iPart.slice(1, -1)}
              </em>
            );
          }
          return iPart;
        });
      });
    });
  });
}
