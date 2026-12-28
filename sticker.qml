import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Dialogs
import QtQuick.Layouts

ApplicationWindow {
    id: win
    required property var backend
    property bool ready: false
    property bool busy: false
    property int file: 0
    property int videoWidth: 1
    property int videoHeight: 1

    visible: true
    width: 820
    height: 520
    minimumWidth: 760
    minimumHeight: 480
    title: "Stiker WhatsApp"
    Material.theme: Material.Dark
    Material.accent: "#25d366"
    color: "#111418"

    function refresh() { if (ready) throttle.start() }

    Timer {
        id: throttle
        interval: 80
        onTriggered: preview.source = "image://frame/" + [win.file, start.value, posx.value, posy.value, zoom.value].join("/")
    }

    Connections {
        target: win.backend
        function onLoaded(total, w, h) {
            win.videoWidth = w
            win.videoHeight = h
            start.to = Math.max(0, total - 0.2)
            start.value = 0
            length.to = total
            length.value = total
            posx.value = 0.5
            posy.value = 0.5
            zoom.value = 1
            win.file += 1
            win.ready = true
            status.text = ""
            win.refresh()
        }
        function onDone(ok, message) {
            win.busy = false
            status.color = ok ? "#25d366" : "#ff6b6b"
            status.text = message
        }
    }

    FileDialog {
        id: openDialog
        nameFilters: ["Video / GIF (*.mp4 *.mkv *.webm *.mov *.gif)", "Semua file (*)"]
        onAccepted: win.backend.open(selectedFile)
    }
    FileDialog {
        id: saveDialog
        fileMode: FileDialog.SaveFile
        defaultSuffix: "mp4"
        nameFilters: ["MP4 (*.mp4)"]
        onAccepted: {
            win.busy = true
            status.color = "#c8ccd2"
            status.text = "Memproses..."
            win.backend.save(selectedFile, start.value, length.value, posx.value, posy.value, zoom.value)
        }
    }

    DropArea {
        anchors.fill: parent
        onDropped: drop => { if (drop.hasUrls && !win.busy) win.backend.open(drop.urls[0]) }
    }

    component Setting: ColumnLayout {
        property alias label: name.text
        property alias value: slider.value
        property alias from: slider.from
        property alias to: slider.to
        property string shown: value.toFixed(2)
        spacing: 0
        Layout.fillWidth: true
        RowLayout {
            Label { id: name; Layout.fillWidth: true }
            Label { text: shown; opacity: 0.6 }
        }
        Slider {
            id: slider
            Layout.fillWidth: true
            Accessible.name: name.text
            onValueChanged: win.refresh()
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 24

        Rectangle {
            Layout.preferredWidth: 384
            Layout.preferredHeight: 384
            Layout.alignment: Qt.AlignVCenter
            radius: 16
            color: "#1b2027"

            Image {
                id: preview
                anchors.fill: parent
                asynchronous: true
                cache: false
                retainWhileLoading: true
            }
            Label {
                anchors.centerIn: parent
                visible: !win.ready
                horizontalAlignment: Text.AlignHCenter
                text: "Tarik video ke sini\natau klik Buka file"
                opacity: 0.6
            }
            MouseArea {
                anchors.fill: parent
                enabled: win.ready
                cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                property point last
                // geser gambar = geser kotak ke arah sebaliknya
                function moved(pos, delta, extent) {
                    const side = Math.min(win.videoWidth, win.videoHeight) / zoom.value
                    const room = extent - side
                    return room > 0 ? Math.max(0, Math.min(1, pos - delta * side / width / room)) : pos
                }
                onPressed: mouse => last = Qt.point(mouse.x, mouse.y)
                onPositionChanged: mouse => {
                    posx.value = moved(posx.value, mouse.x - last.x, win.videoWidth)
                    posy.value = moved(posy.value, mouse.y - last.y, win.videoHeight)
                    last = Qt.point(mouse.x, mouse.y)
                }
                onWheel: wheel => zoom.value = Math.max(1, Math.min(3, zoom.value + wheel.angleDelta.y / 1200))
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6

            Button {
                text: "Buka file"
                Layout.fillWidth: true
                enabled: !win.busy
                onClicked: openDialog.open()
            }
            Setting { id: posx; label: "Kiri - kanan"; value: 0.5; enabled: win.ready }
            Setting { id: posy; label: "Atas - bawah"; value: 0.5; enabled: win.ready }
            Setting { id: zoom; label: "Zoom"; from: 1; to: 3; value: 1; enabled: win.ready; shown: value.toFixed(2) + "x" }
            Setting { id: start; label: "Mulai"; enabled: win.ready; shown: value.toFixed(1) + " dtk" }
            Setting { id: length; label: "Durasi"; from: 0.5; enabled: win.ready; shown: value.toFixed(1) + " dtk" }
            Item { Layout.fillHeight: true }
            Label {
                id: status
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                wrapMode: Text.Wrap
                maximumLineCount: 4
                elide: Text.ElideRight
            }
            ProgressBar { Layout.fillWidth: true; indeterminate: true; visible: win.busy }
            Button {
                text: "Simpan video"
                highlighted: true
                Layout.fillWidth: true
                enabled: win.ready && !win.busy
                onClicked: {
                    saveDialog.selectedFile = win.backend.suggestion()
                    saveDialog.open()
                }
            }
        }
    }
}
