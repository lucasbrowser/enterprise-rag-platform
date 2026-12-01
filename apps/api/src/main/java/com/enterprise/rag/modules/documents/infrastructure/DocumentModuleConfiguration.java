package com.enterprise.rag.modules.documents.infrastructure;

import java.time.Clock;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class DocumentModuleConfiguration {

    @Bean
    Clock documentClock() {
        return Clock.systemUTC();
    }
}
