"use client";

import { useState, useRef } from "react";

interface UploadAreaProps {
  onUpload: (file: File) => Promise<void>;
  uploading: boolean;
}

export default function UploadArea({ onUpload, uploading }: UploadAreaProps) {
  const [dragging, setDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f) setFile(f);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) setFile(f);
  };

  const handleUpload = async () => {
    if (!file) return;
    await onUpload(file);
    setFile(null);
  };

  return (
    <div className="upload-area-wrap">
      <style>{`
        .upload-area-wrap {
          background: var(--bg-surface);
          border: 1px solid var(--border);
          border-radius: var(--radius-xl);
          padding: var(--space-6);
          box-shadow: var(--shadow-md);
        }
        .upload-dropzone {
          border: 1.5px dashed ${dragging ? "var(--accent-blue)" : "var(--border)"};
          border-radius: var(--radius-lg);
          padding: var(--space-8) var(--space-6);
          text-align: center;
          cursor: pointer;
          transition: all var(--duration-normal) var(--ease-out);
          background: ${dragging ? "rgba(75, 139, 255, 0.04)" : "transparent"};
        }
        .upload-dropzone:hover {
          border-color: var(--accent-blue);
          background: rgba(75, 139, 255, 0.03);
        }
        .upload-icon-wrap {
          width: 40px;
          height: 40px;
          margin: 0 auto var(--space-3);
          border-radius: var(--radius-lg);
          background: rgba(75, 139, 255, 0.08);
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--accent-blue);
        }
        .upload-title {
          font-size: var(--text-sm);
          font-weight: var(--weight-medium);
          color: var(--text-primary);
          margin-bottom: var(--space-1);
        }
        .upload-hint {
          font-size: var(--text-xs);
          color: var(--text-tertiary);
        }
        .upload-formats {
          display: flex;
          justify-content: center;
          gap: var(--space-2);
          margin-top: var(--space-4);
        }
        .upload-format {
          font-size: 0.625rem;
          padding: 2px 8px;
          border-radius: var(--radius-full);
          background: var(--bg-elevated);
          color: var(--text-tertiary);
          border: 1px solid var(--border-subtle);
        }
        .upload-file-info {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--space-3);
          margin-top: var(--space-3);
          border-radius: var(--radius-md);
          background: var(--bg-elevated);
          border: 1px solid var(--border);
        }
        .upload-file-name {
          font-size: var(--text-xs);
          color: var(--text-primary);
          font-weight: var(--weight-medium);
        }
        .upload-file-size {
          font-size: 0.625rem;
          color: var(--text-tertiary);
        }
        .upload-progress-bar {
          height: 3px;
          border-radius: var(--radius-full);
          background: var(--bg-elevated);
          margin-top: var(--space-3);
          overflow: hidden;
        }
        .upload-progress-fill {
          height: 100%;
          background: var(--accent-blue);
          border-radius: var(--radius-full);
          width: 0%;
          animation: uploadProgress 2s var(--ease-out) forwards;
        }
        @keyframes uploadProgress {
          0% { width: 0%; }
          30% { width: 30%; }
          70% { width: 70%; }
          100% { width: 100%; }
        }
        .upload-btn {
          width: 100%;
          margin-top: var(--space-3);
          padding: var(--space-2) var(--space-4);
          border-radius: var(--radius-md);
          border: none;
          background: var(--accent-blue);
          color: white;
          font-size: var(--text-sm);
          font-weight: var(--weight-semibold);
          transition: opacity var(--duration-fast) var(--ease-out);
        }
        .upload-btn:hover { opacity: 0.9; }
        .upload-btn:disabled { opacity: 0.4; cursor: not-allowed; }
        .upload-hidden-input { display: none; }
      `}</style>

      <div
        className="upload-dropzone"
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <div className="upload-icon-wrap">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </div>
        <div className="upload-title">Upload Documents</div>
        <div className="upload-hint">Drag & drop or click to browse</div>
        <div className="upload-formats">
          <span className="upload-format">PDF</span>
          <span className="upload-format">PNG</span>
          <span className="upload-format">JPG</span>
          <span className="upload-format">CSV</span>
          <span className="upload-format">TXT</span>
        </div>
      </div>

      <input ref={inputRef} type="file" className="upload-hidden-input" onChange={handleChange} accept=".pdf,.png,.jpg,.jpeg,.csv,.txt" />

      {file && !uploading && (
        <div className="upload-file-info">
          <div>
            <div className="upload-file-name">{file.name}</div>
            <div className="upload-file-size">{(file.size / 1024).toFixed(0)} KB</div>
          </div>
          <button className="upload-btn" onClick={handleUpload}>Process</button>
        </div>
      )}

      {uploading && (
        <>
          <div className="upload-file-info">
            <div className="upload-file-name">{file?.name}</div>
          </div>
          <div className="upload-progress-bar">
            <div className="upload-progress-fill" />
          </div>
        </>
      )}
    </div>
  );
}
