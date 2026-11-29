#So this is the CSV merger that will set on the webserver and combine our data into one large CSV.
import csv

def merge_csv_files(input_files, output_file):
    with open(output_file, 'w', newline='') as outfile:
        writer = csv.writer(outfile)
        for input_file in input_files:
            with open(input_file, 'r') as infile:
                reader = csv.reader(infile)
                for row in reader:
                    writer.writerow(row)

if __name__ == "__main__":
    input_files = ["file1.csv", "file2.csv"]
    output_file = "merged.csv"
    merge_csv_files(input_files, output_file)
