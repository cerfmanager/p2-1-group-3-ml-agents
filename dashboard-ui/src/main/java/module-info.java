module com.example.dashboardui {

    requires javafx.controls;
    requires javafx.fxml;
    requires java.net.http;
    requires com.fasterxml.jackson.annotation;
    requires com.fasterxml.jackson.databind;

    exports com.example.dashboardui;

    exports com.example.dashboardui.model;
    exports com.example.dashboardui.service;

    opens com.example.dashboardui.controller to javafx.fxml;
}
