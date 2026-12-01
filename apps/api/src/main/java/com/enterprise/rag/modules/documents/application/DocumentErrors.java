package com.enterprise.rag.modules.documents.application;

public final class DocumentErrors {

    private DocumentErrors() {
    }

    public static class InvalidUpload extends RuntimeException {
        public InvalidUpload(String message) {
            super(message);
        }
    }

    public static class UploadTooLarge extends RuntimeException {
        public UploadTooLarge() {
            super("Document exceeds the configured upload limit.");
        }
    }

    public static class UnsupportedDocumentType extends RuntimeException {
        public UnsupportedDocumentType() {
            super("Only PDF and UTF-8 plain text documents are supported.");
        }
    }

    public static class DocumentNotFound extends RuntimeException {
        public DocumentNotFound() {
            super("Document was not found.");
        }
    }

    public static class VersionConflict extends RuntimeException {
        public VersionConflict(Throwable cause) {
            super("A document version was created concurrently. Retry the upload.", cause);
        }
    }

    public static class StorageFailure extends RuntimeException {
        public StorageFailure(String message, Throwable cause) {
            super(message, cause);
        }
    }
}
