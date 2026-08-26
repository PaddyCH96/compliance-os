import { HttpClient, PaginatedResponse, PaginationParams } from "../http";

export interface Document {
  id: string;
  type: "kyc" | "aml" | "sanctions" | "pep" | "adverse_media" | "custom";
  status: "pending" | "processing" | "completed" | "failed";
  name: string;
  mime_type: string;
  size_bytes: number;
  url: string;
  extracted_data: Record<string, unknown> | null;
  uploaded_by: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentFilters extends PaginationParams {
  type?: Document["type"];
  status?: Document["status"];
  uploaded_by?: string;
  date_from?: string;
  date_to?: string;
}

export interface DocumentUploadOptions {
  type: Document["type"];
  name: string;
  mime_type: string;
  content: Buffer | ArrayBuffer | Blob | string;
  metadata?: Record<string, unknown>;
}

export interface ExtractedDocumentData {
  document_id: string;
  fields: Record<string, unknown>;
  confidence: number;
  extracted_at: string;
}

export class DocumentsResource {
  constructor(private readonly http: HttpClient) {}

  async list(
    filters?: DocumentFilters
  ): Promise<PaginatedResponse<Document>> {
    return this.http.request<PaginatedResponse<Document>>({
      method: "GET",
      path: "/v1/documents",
      params: filters as Record<string, string | number | boolean | undefined>,
    });
  }

  async get(id: string): Promise<Document> {
    return this.http.request<Document>({
      method: "GET",
      path: `/v1/documents/${id}`,
    });
  }

  async upload(options: DocumentUploadOptions): Promise<Document> {
    return this.http.request<Document>({
      method: "POST",
      path: "/v1/documents",
      body: options,
    });
  }

  async delete(id: string): Promise<void> {
    return this.http.request<void>({
      method: "DELETE",
      path: `/v1/documents/${id}`,
    });
  }

  async getExtractedData(id: string): Promise<ExtractedDocumentData> {
    return this.http.request<ExtractedDocumentData>({
      method: "GET",
      path: `/v1/documents/${id}/extracted-data`,
    });
  }

  async reprocess(id: string): Promise<Document> {
    return this.http.request<Document>({
      method: "POST",
      path: `/v1/documents/${id}/reprocess`,
    });
  }
}
