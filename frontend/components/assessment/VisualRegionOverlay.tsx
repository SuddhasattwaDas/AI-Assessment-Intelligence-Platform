"use client";

import React from "react";
import { cn } from "@/lib/utils";

interface VisualRegionOverlayProps {
  regions: any[];
  pageWidth?: number;
  pageHeight?: number;
  containerWidth: number;
  containerHeight: number;
}

export function VisualRegionOverlay({ 
  regions, 
  pageWidth = 800, 
  pageHeight = 1000,
  containerWidth,
  containerHeight
}: {
  regions: any[];
  pageWidth?: number;
  pageHeight?: number;
  containerWidth: number;
  containerHeight: number;
}) {
  // Calculate scale factors from PDF coordinates to container coordinates
  const scaleX = containerWidth / pageWidth;
  const scaleY = containerHeight / pageHeight;
  
  // Filter out regions without valid bboxes
  const validRegions = regions.filter((region) => {
    const bbox = region.bbox;
    if (!bbox) return false;
    if (typeof bbox.x0 !== 'number' || typeof bbox.y0 !== 'number' || 
        typeof bbox.x1 !== 'number' || typeof bbox.y1 !== 'number') {
      return false;
    }
    // Skip zero-area or invalid bboxes
    if (bbox.x1 <= bbox.x0 || bbox.y1 <= bbox.y0) return false;
    return true;
  });

  return (
    <div className="absolute inset-0 pointer-events-none">
      {validRegions.map((region, i) => {
        const bbox = region.bbox;
        const x = bbox.x0 * scaleX;
        const y = bbox.y0 * scaleY;
        const width = (bbox.x1 - bbox.x0) * scaleX;
        const height = (bbox.y1 - bbox.y0) * scaleY;
        
        return (
          <div
            key={i}
            className="absolute border-2 border-primary-500 bg-primary-50/30 transition-all duration-200"
            style={{
              left: `${x}px`,
              top: `${y}px`,
              width: `${width}px`,
              height: `${height}px`,
            }}
            title={`Q${region.question_number}: ${region.text_preview || ""}`}
          >
            <div className="absolute -top-5 left-0 flex items-center gap-1 bg-primary-600 text-white text-xs px-1.5 py-0.5 rounded whitespace-nowrap -translate-y-full">
              <span>Q{region.question_number}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}