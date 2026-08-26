export class ComplianceOSError extends Error {
  public readonly statusCode: number;
  public readonly response?: unknown;

  constructor(message: string, statusCode: number, response?: unknown) {
    super(message);
    this.name = "ComplianceOSError";
    this.statusCode = statusCode;
    this.response = response;
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

export class AuthenticationError extends ComplianceOSError {
  constructor(message = "Authentication failed", response?: unknown) {
    super(message, 401, response);
    this.name = "AuthenticationError";
  }
}

export class ScopeError extends ComplianceOSError {
  public readonly requiredScope: string;

  constructor(requiredScope: string, response?: unknown) {
    super(
      `Insufficient scope: '${requiredScope}' required`,
      403,
      response
    );
    this.name = "ScopeError";
    this.requiredScope = requiredScope;
  }
}

export class RateLimitError extends ComplianceOSError {
  public readonly retryAfter: number;

  constructor(retryAfter: number, response?: unknown) {
    super(`Rate limit exceeded. Retry after ${retryAfter}s`, 429, response);
    this.name = "RateLimitError";
    this.retryAfter = retryAfter;
  }
}

export class NotFoundError extends ComplianceOSError {
  constructor(message = "Resource not found", response?: unknown) {
    super(message, 404, response);
    this.name = "NotFoundError";
  }
}

export class ValidationError extends ComplianceOSError {
  public readonly errors: unknown;

  constructor(errors: unknown, response?: unknown) {
    super("Validation failed", 422, response);
    this.name = "ValidationError";
    this.errors = errors;
  }
}
