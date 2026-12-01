package com.example.dashboardui.controller;

import com.example.dashboardui.model.Run;
import com.example.dashboardui.service.ApiClient;
import javafx.fxml.FXML;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.control.TableColumn;
import javafx.scene.control.TableView;

import java.time.LocalDateTime;
import javafx.animation.KeyFrame;
import javafx.animation.Timeline;
import javafx.scene.control.cell.PropertyValueFactory;
import javafx.util.Duration;
import java.time.format.DateTimeFormatter;
import java.util.List;

public class DashboardController {

    public Button refreshButton;
    @FXML
    private TableView<Run> runsTable;

    @FXML
    private TableColumn<Run, String> runIdColumn;

    @FXML
    private TableColumn<Run, String> hyperparameterColumn;

    @FXML
    private TableColumn<Run, Double> valueColumn;

    @FXML
    private TableColumn<Run, Integer> repetitionColumn;

    @FXML
    private TableColumn<Run, String> statusColumn;

    @FXML
    private Label currentParameterLabel;

    @FXML
    private Label parameterValuesLabel;

    @FXML
    private Label testedValuesLabel;

    @FXML
    private Label overallProgressLabel;

    @FXML
    private Label runningRunsLabel;

    @FXML
    private Label completedRunsLabel;

    @FXML
    private Label pendingRunsLabel;

    @FXML
    private Label lastRefreshLabel;

    @FXML
    private Label failedRunsLabel;

    @FXML
    private Label betaStatusLabel;

    @FXML
    private Label epsilonStatusLabel;

    @FXML
    private Label lambdaStatusLabel;

    @FXML
    private Label gammaStatusLabel;

    private final ApiClient apiClient = new ApiClient();

    @FXML
    public void initialize() {

        runIdColumn.setCellValueFactory(
            new PropertyValueFactory<>("runId"));

        hyperparameterColumn.setCellValueFactory(
            new PropertyValueFactory<>("hyperparameter"));

        valueColumn.setCellValueFactory(
            new PropertyValueFactory<>("value"));

        repetitionColumn.setCellValueFactory(
            new PropertyValueFactory<>("repetition"));

        statusColumn.setCellValueFactory(
            new PropertyValueFactory<>("status"));
        refreshData();
        startAutoRefresh();

    }


    @FXML
    private void refreshData() {

        List<Run> runs = apiClient.getRuns();

        updateRunsTable(runs);

        updateSummary(runs);

        updateExperimentOverview(runs);

        updateParameterProgress(runs);

        updateLastRefresh();
    }

    private void updateRunsTable(java.util.List<Run> runs) {

        runsTable.getItems().setAll(runs);
    }

    private void updateSummary(List<Run> runs) {

        int pending = 0;
        int running = 0;
        int completed = 0;
        int failed = 0;

        for (Run run : runs) {

            if (run.getStatus().equalsIgnoreCase("pending")) {
                pending++;
            }

            else if (run.getStatus().equalsIgnoreCase("running")) {
                running++;
            }

            else if (run.getStatus().equalsIgnoreCase("completed")) {
                completed++;
            }

            else if (run.getStatus().equalsIgnoreCase("failed")) {
                failed++;
            }
        }

        pendingRunsLabel.setText(String.valueOf(pending));
        runningRunsLabel.setText(String.valueOf(running));
        completedRunsLabel.setText(String.valueOf(completed));
        failedRunsLabel.setText(String.valueOf(failed));
    }

    private void updateExperimentOverview(List<Run> runs) {

        int totalRuns = runs.size();

        int completedRuns = 0;

        for (Run run : runs) {

            if (run.getStatus().equalsIgnoreCase("completed")) {
                completedRuns++;
            }
        }

        overallProgressLabel.setText(
            completedRuns + " / " + totalRuns + " runs"
        );

        String currentParameter = "None";

        for (Run run : runs) {

            if (!run.getStatus().equalsIgnoreCase("completed")) {

                currentParameter =
                    run.getHyperparameter();

                break;
            }
        }

        currentParameterLabel.setText(currentParameter);

        int totalValues = 0;
        int completedValues = 0;

        switch (currentParameter.toLowerCase()) {

            case "beta":
                parameterValuesLabel.setText(
                    "0.0001 - 0.01"
                );
                totalValues = 12;
                break;

            case "epsilon":
                parameterValuesLabel.setText(
                    "0.1 - 0.3"
                );
                totalValues = 5;
                break;

            case "lambd":
            case "lambda":
                parameterValuesLabel.setText(
                    "0.9 - 0.95"
                );
                totalValues = 6;
                break;

            case "gamma":
                parameterValuesLabel.setText(
                    "0.80 - 0.995"
                );
                totalValues = 7;
                break;
        }

        for (Run run : runs) {

            if (run.getHyperparameter()
                .equalsIgnoreCase(currentParameter)
                &&
                run.getStatus()
                    .equalsIgnoreCase("completed")) {

                completedValues++;
            }
        }

        testedValuesLabel.setText(completedValues + " / " + totalValues + " runs");
    }

    private void updateParameterProgress(List<Run> runs) {

        updateSingleParameter(runs, "beta", betaStatusLabel);

        updateSingleParameter(runs, "epsilon", epsilonStatusLabel);

        updateSingleParameter(runs, "lambd", lambdaStatusLabel);

        updateSingleParameter(runs, "gamma", gammaStatusLabel);
    }

    private void updateSingleParameter(List<Run> runs, String parameter, Label label) {

        int total = 0;
        int completed = 0;

        for (Run run : runs) {

            if (run.getHyperparameter()
                .equalsIgnoreCase(parameter)) {

                total++;

                if (run.getStatus()
                    .equalsIgnoreCase("completed")) {

                    completed++;
                }
            }
        }

        label.setText(completed + " / " + total + " tested");
    }

    private void startAutoRefresh() {

        Timeline timeline = new Timeline(
            new KeyFrame(
                Duration.seconds(30),
                e -> refreshData()
            )
        );

        timeline.setCycleCount(
            Timeline.INDEFINITE
        );

        timeline.play();
    }

    private void updateLastRefresh() {

        DateTimeFormatter formatter =
            DateTimeFormatter.ofPattern("HH:mm:ss");

        lastRefreshLabel.setText(
            LocalDateTime.now()
                .format(formatter)
        );
    }

}
