// Power Query M — Scoped Power BI Snapshot Package Loader
// Usage: Extract `Chinar_PowerBI_Snapshot_<dataset>_rev<r>.zip` exported from the
//        Chinar Intelligence Reports screen to a local folder, set the Power BI
//        parameter `SnapshotFolder` to that folder path, and call LoadSnapshotCsv("<table_name>").

let
    LoadSnapshotCsv = (TableName as text) as table =>
        let
            FolderFiles = Folder.Files(SnapshotFolder),
            TargetFile = Table.SelectRows(FolderFiles, each [Name] = TableName & ".csv"),
            FirstBinary = TargetFile{0}[Content],
            RawCsv = Csv.Document(
                FirstBinary,
                [
                    Delimiter = ",",
                    Encoding = 65001,
                    QuoteStyle = QuoteStyle.Csv
                ]
            ),
            Promoted = Table.PromoteHeaders(RawCsv, [PromoteAllScalars = true])
        in
            Promoted
in
    LoadSnapshotCsv
