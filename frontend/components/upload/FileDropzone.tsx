"use client";

import { useRef } from "react";
import { Upload, X, FileText } from "lucide-react";

interface FileDropzoneProps {
  title: string;
  highlight: string;
  file: File | null;
  onFileChange: (file: File) => void;
  onRemove: () => void;
}

export default function FileDropzone({
  title,
  highlight,
  file,
  onFileChange,
  onRemove,
}: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const selectedFile = event.target.files?.[0];

    if (selectedFile) {
      onFileChange(selectedFile);
    }
  };

  return (
    <div className="relative">
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,image/*"
        className="hidden"
        onChange={handleFileChange}
      />

      {!file ? (
        <button
          onClick={() => inputRef.current?.click()}
          className="flex h-[150px] w-full flex-col items-center justify-center rounded-2xl border border-dashed border-gray-300 bg-white transition hover:border-orange-400 hover:bg-orange-50/30"
        >
          <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-gray-100">
            <Upload size={18} />
          </div>

          <p className="text-sm text-gray-600">
            Upload{" "}
            <span className="font-semibold text-orange-600">
              {highlight}
            </span>
          </p>

          <p className="mt-1 text-xs text-gray-400">
            Max 10MB
          </p>
        </button>
      ) : (
        <div className="flex h-[150px] items-center justify-center rounded-2xl border border-dashed border-gray-300 bg-white p-5">
          <div className="relative flex w-full items-center gap-3 rounded-xl bg-gray-50 p-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-red-50 text-red-500">
              <FileText size={20} />
            </div>

            <div className="min-w-0 flex-1 text-left">
              <p className="truncate text-sm font-medium text-gray-700">
                {file.name}
              </p>

              <p className="text-xs text-gray-400">
                {(file.size / 1024 / 1024).toFixed(1)} MB
              </p>
            </div>

            <button
              onClick={onRemove}
              className="absolute -right-2 -top-2 flex h-6 w-6 items-center justify-center rounded-full bg-zinc-700 text-white"
            >
              <X size={14} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}