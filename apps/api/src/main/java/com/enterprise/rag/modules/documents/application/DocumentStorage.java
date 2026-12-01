package com.enterprise.rag.modules.documents.application;

import java.io.InputStream;

public interface DocumentStorage {

    void put(String objectKey, byte[] content, String contentType);

    InputStream open(String objectKey);

    void delete(String objectKey);
}
