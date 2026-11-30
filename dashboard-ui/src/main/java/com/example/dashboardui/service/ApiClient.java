package com.example.dashboardui.service;

import com.example.dashboardui.model.Run;
import com.example.dashboardui.model.Summary;

import java.util.List;

public class ApiClient {

    private static final String BASE_URL =
        "https://team3project21.fse-cslab.nl";

    public boolean isServerReachable() {
        return true;
    }

    public List<Run> getRuns() {

        return List.of(
            new Run(
                "run-001",
                "cfg-01",
                "learning_rate",
                0.001,
                1,
                "config1.yaml",
                "RUNNING",
                "machine-01"
            ),

            new Run(
                "run-002",
                "cfg-02",
                "batch_size",
                64.0,
                2,
                "config2.yaml",
                "PENDING",
                null
            ),

            new Run(
                "run-003",
                "cfg-03",
                "gamma",
                0.99,
                1,
                "config3.yaml",
                "COMPLETED",
                "machine-02"
            )
        );
    }

    public Summary getSummary() {

        return new Summary(
            15,
            3,
            42,
            1
        );
    }
}
