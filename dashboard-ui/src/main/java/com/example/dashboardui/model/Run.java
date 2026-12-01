package com.example.dashboardui.model;

import com.fasterxml.jackson.annotation.JsonProperty;

public class Run {

    @JsonProperty("run_id")
    private String runId;

    @JsonProperty("config_id")
    private String configId;

    @JsonProperty("hyperparameter")
    private String hyperparameter;

    @JsonProperty("value")
    private Double value;

    @JsonProperty("repetition")
    private int repetition;

    @JsonProperty("status")
    private String status;

    @JsonProperty("machine_id")
    private String machineId;

    public Run() {
    }

    public String getRunId() {
        return runId;
    }

    public void setRunId(String runId) {
        this.runId = runId;
    }

    public String getConfigId() {
        return configId;
    }

    public void setConfigId(String configId) {
        this.configId = configId;
    }

    public String getHyperparameter() {
        return hyperparameter;
    }

    public void setHyperparameter(String hyperparameter) {
        this.hyperparameter = hyperparameter;
    }

    public Double getValue() {
        return value;
    }

    public void setValue(Double value) {
        this.value = value;
    }

    public int getRepetition() {
        return repetition;
    }

    public void setRepetition(int repetition) {
        this.repetition = repetition;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public String getMachineId() {
        return machineId;
    }

    public void setMachineId(String machineId) {
        this.machineId = machineId;
    }
}
