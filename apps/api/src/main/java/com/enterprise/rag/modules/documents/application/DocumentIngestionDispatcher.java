package com.enterprise.rag.modules.documents.application;

import java.util.UUID;

public interface DocumentIngestionDispatcher {
    void dispatch(UUID ingestionJobId);
}
