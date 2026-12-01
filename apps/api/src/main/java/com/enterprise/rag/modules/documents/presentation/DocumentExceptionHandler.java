package com.enterprise.rag.modules.documents.presentation;

import static com.enterprise.rag.modules.documents.application.DocumentErrors.DocumentNotFound;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.InvalidUpload;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.StorageFailure;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.UnsupportedDocumentType;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.UploadTooLarge;
import static com.enterprise.rag.modules.documents.application.DocumentErrors.VersionConflict;

import java.io.IOException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.multipart.MaxUploadSizeExceededException;

@RestControllerAdvice(assignableTypes = DocumentController.class)
public class DocumentExceptionHandler {

    @ExceptionHandler({InvalidUpload.class, IOException.class})
    ProblemDetail invalidUpload(Exception exception) {
        return problem(HttpStatus.BAD_REQUEST, "Invalid document upload.");
    }

    @ExceptionHandler({UploadTooLarge.class, MaxUploadSizeExceededException.class})
    ProblemDetail uploadTooLarge(Exception exception) {
        return problem(HttpStatus.CONTENT_TOO_LARGE, "Document exceeds the configured upload limit.");
    }

    @ExceptionHandler(UnsupportedDocumentType.class)
    ProblemDetail unsupportedType(UnsupportedDocumentType exception) {
        return problem(HttpStatus.UNSUPPORTED_MEDIA_TYPE, exception.getMessage());
    }

    @ExceptionHandler(DocumentNotFound.class)
    ProblemDetail notFound(DocumentNotFound exception) {
        return problem(HttpStatus.NOT_FOUND, exception.getMessage());
    }

    @ExceptionHandler(VersionConflict.class)
    ProblemDetail versionConflict(VersionConflict exception) {
        return problem(HttpStatus.CONFLICT, exception.getMessage());
    }

    @ExceptionHandler(StorageFailure.class)
    ProblemDetail storageUnavailable(StorageFailure exception) {
        return problem(HttpStatus.BAD_GATEWAY, "Document storage is unavailable.");
    }

    @ExceptionHandler(AccessDeniedException.class)
    ProblemDetail forbidden(AccessDeniedException exception) {
        return problem(HttpStatus.FORBIDDEN, "The authenticated identity has no valid tenant scope.");
    }

    private static ProblemDetail problem(HttpStatus status, String detail) {
        return ProblemDetail.forStatusAndDetail(status, detail);
    }
}
