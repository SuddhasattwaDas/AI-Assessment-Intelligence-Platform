"use client";

import { useRef, useEffect, useState, useCallback } from "react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Document, Page, pdfjs } from "react-pdf";
import { Minus, Plus, ChevronLeft, ChevronRight, RotateCcw, Search } from "lucide-react";
import { VisualRegionOverlay } from "./VisualRegionOverlay";
import { VisualRegion } from "@/types/assessment";

pdfjs.GlobalWorkerOptions.workerSrc = `//cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjs.version}/pdf.worker.min.mjs`;

interface AnswerSheetViewerProps {
  selectedQuestion: any;
  selectedMapping: any;
  selectedAnswer: any;
  selectedGrading: any;
  selectedVisualRegions: VisualRegion[];
  currentPage: number;
  setCurrentPage: (page: number | ((prev: number) => number)) => void;
  zoom: number;
  setZoom: (zoom: number | ((prev: number) => number)) => void;
  totalPages: number;
  fullWidth?: boolean;
  assessmentId?: string;
}

export function AnswerSheetViewer({
  selectedQuestion,
  selectedMapping,
  selectedAnswer,
  selectedGrading,
  selectedVisualRegions,
  currentPage,
  setCurrentPage,
  zoom,
  setZoom,
  totalPages,
  fullWidth = false,
  assessmentId,
}: AnswerSheetViewerProps) {
  const [numPages, setNumPages] = useState(totalPages || 0);
  const [pageWidth, setPageWidth] = useState(0);
  const [pageHeight, setPageHeight] = useState(0);
  const [pdfLoaded, setPdfLoaded] = useState(false);
  const [pdfError, setPdfError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        // We don't need to store container size for rendering
      }
    });

    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    return () => resizeObserver.disconnect();
  }, []);

  const handleDocumentLoad = useCallback(({ numPages: np }: { numPages: number }) => {
    setNumPages(np);
    setPdfLoaded(true);
    setPdfError(null);
  }, []);

  const handlePageLoad = useCallback((page: { width: number; height: number }) => {
    setPageWidth(page.width);
    setPageHeight(page.height);
  }, []);

  const handleZoomIn = useCallback(() => {
    setZoom((prev) => Math.min(prev + 0.25, 3));
  }, [setZoom]);

  const handleZoomOut = useCallback(() => {
    setZoom((prev) => Math.max(prev - 0.25, 0.5));
  }, [setZoom]);

  const handleZoomReset = useCallback(() => {
    setZoom(1);
  }, [setZoom]);

  const handlePrevPage = useCallback(() => {
    setCurrentPage((prev) => Math.max(prev - 1, 1));
  }, [setCurrentPage]);

  const handleNextPage = useCallback(() => {
    setCurrentPage((prev) => Math.min(prev + 1, numPages || totalPages));
  }, [setCurrentPage, numPages, totalPages]);

  if (!selectedQuestion) {
    return (
      <div className="flex-1 flex flex-col bg-white">
        <div className="flex h-12 items-center justify-between border-b border-zinc-200 px-4 bg-zinc-50/50">
          <h3 className="font-semibold text-zinc-900">Answer Sheet</h3>
        </div>
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center text-zinc-500">
            <Search className="mx-auto h-16 w-16 text-zinc-300" />
            <p className="mt-4 text-lg">Select a question to view answer sheet</p>
            <p className="mt-1 text-sm">Click on a question from the list to see the corresponding answer region</p>
          </div>
        </div>
      </div>
    );
  }

  const hasVisualRegions = selectedVisualRegions.length > 0;
  const currentPageRegions = selectedVisualRegions.filter((r) => r.page === currentPage);

  const pdfUrl = assessmentId ? `/api/pdf-proxy?assessmentId=${assessmentId}` : "/api/pdf-proxy";

  return (
    <div className="flex-1 flex flex-col bg-white min-h-0">
      {/* Toolbar */}
      <div className="flex h-12 items-center justify-between border-b border-zinc-200 px-4 bg-zinc-50/50">
        <div className="flex items-center gap-2">
          <h3 className="font-semibold text-zinc-900">Answer Sheet</h3>
          {selectedQuestion && (
            <Badge variant="secondary" className="text-xs bg-primary-100 text-primary-700">
              Q{selectedQuestion.question_number}
            </Badge>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Zoom Controls */}
          <div className="flex items-center gap-1 border border-zinc-200 rounded-lg bg-white p-1">
            <Button
              variant="ghost"
              size="icon"
              onClick={handleZoomOut}
              disabled={zoom <= 0.5}
              className="h-7 w-7 p-0"
              aria-label="Zoom out"
            >
              <Minus size={16} />
            </Button>
            <span className="px-2 text-sm font-mono text-zinc-700 min-w-[50px] text-center">
              {Math.round(zoom * 100)}%
            </span>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleZoomIn}
              disabled={zoom >= 3}
              className="h-7 w-7 p-0"
              aria-label="Zoom in"
            >
              <Plus size={16} />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleZoomReset}
              className="h-7 w-7 p-0 ml-1"
              aria-label="Reset zoom"
            >
              <RotateCcw size={16} />
            </Button>
          </div>

          <Separator orientation="vertical" className="h-6 mx-2" />

          {/* Page Navigation */}
          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              size="icon"
              onClick={handlePrevPage}
              disabled={currentPage <= 1}
              className="h-7 w-7 p-0"
              aria-label="Previous page"
            >
              <ChevronLeft size={16} />
            </Button>
            <span className="px-2 text-sm text-zinc-700 min-w-[100px] text-center">
              Page {currentPage} of {numPages || totalPages}
            </span>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleNextPage}
              disabled={currentPage >= (numPages || totalPages)}
              className="h-7 w-7 p-0"
              aria-label="Next page"
            >
              <ChevronRight size={16} />
            </Button>
          </div>
        </div>
      </div>

      {/* Document Viewer */}
      <div className="flex-1 overflow-auto bg-zinc-100/50 p-4" ref={containerRef}>
        <div className="flex justify-center">
          <div
            className="relative bg-white shadow-lg"
            style={{
              width: pageWidth ? `${pageWidth * zoom}px` : "auto",
              height: pageHeight ? `${pageHeight * zoom}px` : "auto",
              transformOrigin: "top center",
            }}
          >
            {pdfLoaded ? (
              <Document
                file={pdfUrl}
                onLoadSuccess={handleDocumentLoad}
                loading={<div className="flex h-96 items-center justify-center">Loading PDF...</div>}
                error={<div className="flex h-96 items-center justify-center text-error-600">Failed to load PDF</div>}
                onLoadError={() => setPdfError("Failed to load PDF")}
              >
                <Page
                  pageNumber={currentPage}
                  scale={zoom}
                  onLoadSuccess={handlePageLoad}
                  renderTextLayer={false}
                  renderAnnotationLayer={false}
                />
              </Document>
            ) : (
              <div className="relative flex min-h-[600px] w-full items-center justify-center bg-zinc-50 border border-zinc-200 rounded-xl">
                {pdfError ? (
                  <div className="text-center text-error-600 p-8">
                    <Search className="mx-auto h-16 w-16 text-zinc-300" />
                    <p className="mt-4 text-lg">Failed to load PDF</p>
                    <p className="mt-1 text-sm text-zinc-500">{pdfError}</p>
                    <Button 
                      variant="outline" 
                      className="mt-4"
                      onClick={() => window.location.reload()}
                    >
                      Retry
                    </Button>
                  </div>
                ) : (
                  <div className="text-center text-zinc-500">
                    <Search className="mx-auto h-16 w-16 text-zinc-300" />
                    <p className="mt-4 text-lg">Loading answer sheet...</p>
                    <p className="mt-1 text-sm">Rendering uploaded student answer sheet PDF</p>
                  </div>
                )}
              </div>
            )}
            
            {/* Highlight Overlay on top of PDF */}
            {pdfLoaded && hasVisualRegions && currentPageRegions.length > 0 && pageWidth && pageHeight && (
              <VisualRegionOverlay
                regions={currentPageRegions}
                pageWidth={pageWidth}
                pageHeight={pageHeight}
                containerWidth={pageWidth * zoom}
                containerHeight={pageHeight * zoom}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}