package com.example.dashboardui.model;

public class Summary {

    private int pending;
    private int running;
    private int completed;
    private int failed;

    public Summary(int pending,
                   int running,
                   int completed,
                   int failed) {

        this.pending = pending;
        this.running = running;
        this.completed = completed;
        this.failed = failed;
    }

    public int getPending() {
        return pending;
    }

    public int getRunning() {
        return running;
    }

    public int getCompleted() {
        return completed;
    }

    public int getFailed() {
        return failed;
    }
}
