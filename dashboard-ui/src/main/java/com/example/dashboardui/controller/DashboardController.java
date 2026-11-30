package com.example.dashboardui.controller;

import com.example.dashboardui.model.Run;
import com.example.dashboardui.model.Summary;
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
    private Label serverStatusLabel;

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


        loadRuns();

        loadSummary();

        updateLastRefresh();
        loadExperimentInfo();
    }

    private void loadRuns() {
        runsTable.getItems()
            .setAll(apiClient.getRuns());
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

    private void loadSummary() {

        Summary summary =
            apiClient.getSummary();

        pendingRunsLabel.setText(
            String.valueOf(summary.getPending()));

        runningRunsLabel.setText(
            String.valueOf(summary.getRunning()));

        completedRunsLabel.setText(
            String.valueOf(summary.getCompleted()));

        failedRunsLabel.setText(
            String.valueOf(summary.getFailed()));
    }

    private void loadExperimentInfo() {

        currentParameterLabel.setText("learning_rate");

        parameterValuesLabel.setText(
            "0.0001, 0.001, 0.01, 0.05");

        testedValuesLabel.setText("2 / 4");

        overallProgressLabel.setText("52 / 120 runs");
    }

}
