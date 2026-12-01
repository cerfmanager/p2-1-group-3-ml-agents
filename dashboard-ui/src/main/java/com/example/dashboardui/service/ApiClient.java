package com.example.dashboardui.service;

import com.example.dashboardui.model.Run;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Arrays;
import java.util.List;

public class ApiClient {

    private static final String BASE_URL =
        "https://team3project21.fse-cslab.nl";

    private final HttpClient client =
        HttpClient.newHttpClient();

    private final ObjectMapper mapper =
        new ObjectMapper();

    public List<Run> getRuns() {

        try {

            HttpRequest request =
                HttpRequest.newBuilder()
                    .uri(URI.create(BASE_URL + "/all_runs/"))
                    .GET()
                    .build();

            HttpResponse<String> response =
                client.send(
                    request,
                    HttpResponse.BodyHandlers.ofString()
                );

            Run[] runs =
                mapper.readValue(
                    response.body(),
                    Run[].class
                );

            return Arrays.asList(runs);

        } catch (Exception e) {

            System.out.println(
                "Could not connect to server."
            );

            return List.of();
        }
    }
}
