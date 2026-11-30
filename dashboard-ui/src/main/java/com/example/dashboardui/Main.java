package com.example.dashboardui;

import javafx.application.Application;
import javafx.fxml.FXMLLoader;
import javafx.scene.Scene;
import javafx.stage.Stage;

public class Main extends Application {

    @Override
    public void start(Stage stage) throws Exception {

        FXMLLoader loader =
            new FXMLLoader(
                Main.class.getResource("/dashboard.fxml")
            );

        Scene scene =
            new Scene(loader.load());
        scene.getStylesheets().add(
            getClass()
                .getResource("/dashboard.css")
                .toExternalForm()
        );

        stage.setTitle("ML Dashboard");
        stage.setScene(scene);
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}
