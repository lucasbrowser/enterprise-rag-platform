package com.enterprise.rag.security;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.Collection;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ResponseBody;
import org.springframework.test.web.servlet.MockMvc;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(properties = {
        "spring.security.oauth2.resourceserver.jwt.issuer-uri=https://issuer.invalid/realms/test",
        "spring.security.oauth2.resourceserver.jwt.audiences[0]=enterprise-rag-api"
})
@AutoConfigureMockMvc
@Import(SecurityAuthorizationTests.TestEndpoints.class)
class SecurityAuthorizationTests {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private Converter<Jwt, AbstractAuthenticationToken> jwtAuthenticationConverter;

    @Test
    void rejectsAnonymousRequestsToApi() throws Exception {
        mockMvc.perform(get("/api/v1/test/access"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void allowsAuthenticatedUsersToRegularApiRoutes() throws Exception {
        mockMvc.perform(get("/api/v1/test/access")
                        .with(user("alice").authorities(new SimpleGrantedAuthority("ROLE_platform-user"))))
                .andExpect(status().isOk());
    }

    @Test
    void requiresAdministratorRoleForAdministrativeRoutes() throws Exception {
        mockMvc.perform(get("/api/v1/admin/test/access")
                        .with(user("alice").authorities(new SimpleGrantedAuthority("ROLE_platform-user"))))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/v1/admin/test/access")
                        .with(user("admin").authorities(new SimpleGrantedAuthority("ROLE_platform-admin"))))
                .andExpect(status().isOk());
    }

    @Test
    void mapsOnlyApiClientRolesAndPreservesScopes() {
        Jwt jwt = Jwt.withTokenValue("test-token")
                .header("alg", "none")
                .claim("scope", "documents:read")
                .claim("resource_access", Map.of(
                        "enterprise-rag-api", Map.of("roles", List.of("platform-user", "platform-admin")),
                        "another-client", Map.of("roles", List.of("untrusted-role"))))
                .build();

        Collection<String> authorities = jwtAuthenticationConverter.convert(jwt).getAuthorities().stream()
                .map(GrantedAuthority::getAuthority)
                .toList();

        assertThat(authorities).contains("ROLE_platform-user", "ROLE_platform-admin", "SCOPE_documents:read");
        assertThat(authorities).doesNotContain("ROLE_untrusted-role");
    }

    @TestConfiguration
    static class TestEndpoints {
        @Bean
        TestProbeController testProbeController() {
            return new TestProbeController();
        }
    }

    @Controller
    static class TestProbeController {
        @GetMapping("/api/v1/test/access")
        @ResponseBody
        String authenticatedProbe() {
            return "ok";
        }

        @GetMapping("/api/v1/admin/test/access")
        @ResponseBody
        String administratorProbe() {
            return "ok";
        }
    }
}
