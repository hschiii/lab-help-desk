# Lab Help Desk

A classroom help queue for hands-on programming labs. Students can put their hands down after requesting help. The teaching assistant sees which seat asked first, what went wrong, and which requests are still open.

![Two waiting students and the receiver's live TCP and UDP events](LabHelp_Screenshot.png)

## Run on one computer

You need Python 3.8 or newer and a browser. No package installation, account, API key, or internet connection is required once Python is installed. Download or extract all files into the same folder.

- **Windows:** Double-click **Start_Windows.bat**, or open a terminal in this folder and run `py -3 app.py`.
- **macOS or Linux:** Open a terminal in this folder and run `python3 app.py`.

The app opens the local page in your browser. If it does not open automatically, copy the printed address into your browser. Keep the terminal open. Use Ctrl+C in that terminal to stop. Restart to clear the queue.

## Try it in one minute

1. Click **Run demo**. Seat 07 requests help with a code error. Seat 12 requests help with setup. Both requests use the same backend as the manual controls.
2. Click **Complete** next to seat 07. Seat 12 moves to the front.
3. Choose seat 03 and **Question**, then click **Request help**. Seat 03 appears behind seat 12. Clicking again keeps the existing place in line.
4. Compare the destination ports in **Receiver log** to the TCP and UDP listener ports above it. The currently selected seat sends a heartbeat every three seconds. A seat disappears from the online list after nine seconds without a heartbeat. Its outstanding ticket stays in the queue.

## How the network code works

The browser provides the student and TA controls. Its local HTTP requests instruct Python to send messages over actual IPv4 sockets to two independent listeners. Only the socket receivers update the queue, presence list, and receiver log. The browser periodically reads that state. Both views share one laptop so an evaluator can exercise both roles. The server binds to 127.0.0.1 and retains its state in memory for the session.

| Application action | Transport and implementation | Reason |
| --- | --- | --- |
| Submit or complete a ticket | The Python client opens a TCP connection and sends a newline-delimited JSON record. The receiver applies the change and returns an application-level OK. | Each action needs a complete record and confirmation. The server assigns queue order when it accepts a request. |
| Announce that a seat is online | The client uses UDP sendto to send one heartbeat datagram. The UDP receiver refreshes the time that seat was last seen. | The latest signal is enough. A future heartbeat refreshes presence if an earlier update is lost. |

Each receiver-log row describes one application record or datagram. The source and destination ports come from the actual sockets. Multiple clicks for the same waiting seat keep one ticket. A completion includes the ticket number so a stale click cannot close a newer request.

## Course connection and AI development

The design applies the best-effort UDP service from Week 7 Part 2, TCP transport from Week 10, and the Python client/server socket exercises in Week 11. The AI coding agent implemented the receivers and interface, ran the application, and tested the demo, queue order, duplicate requests, stale completions, and presence expiry. The PNG shows the live board returned by the running application during that test.

## Files

- **app.py** handles HTTP and the TCP/UDP sockets.
- **board.py** renders the queue, controls, and receiver log.
- **index.html** connects the browser controls to the app.
- **LabHelp_Screenshot.png** shows a completed demo run with two waiting seats.
