# Answers

## Q1 Why does the client get "connection refused" although the app runs?

Answer: The app (gunicorn) listens on 127.0.0.1:8080 only, the loopback address. It is not bound to 0.0.0.0 or to the address 203.0.113.10, so the kernel refuses connections from other hosts. Change the bind address to 0.0.0.0 and check again with `ss -tlnp`.

## Q2 The connection times out. Which layer fails and what do you check next?

Answer: The client sends a SYN three times and the server never answers with a SYN-ACK, so the connection attempt times out. A firewall or security group probably drops the packets, or the route is wrong. Check the filter rules and the path to 198.51.100.20 next.

## Q3 What is wrong with the certificate, and what is the fix?

Answer: The certificate expired. The notAfter date is Dec 11 2026, and the date today is Dec 16 2026, so curl rejects it. Renew the certificate (for example with ACME), install the new certificate, and add monitoring for the days left.

## Q4 Why does curl say that no subject name matches?

Answer: The server sends a certificate for www.example.net and example.net. The Subject Alternative Name (SAN) list does not have api.example.net, so the host name does not match. Install a certificate that lists api.example.net, or fix the SNI and the virtual host selection.

## Q5 Why does the host name not resolve?

Answer: The resolver returns NXDOMAIN: the name reports.corp.example does not exist. A second query for reporting.corp.example returns an address, so the first name is probably a typo. Use the right name, or add the missing record.

## Q6 What happened to the POST request?

Answer: The TCP handshake worked and the server acknowledged the 611 bytes of the request. About 250 ms later the server sent a RST, so the application or a proxy on 203.0.113.80 closed the connection with no response. Read the server log for a crash or a limit.

## Q7 Small requests work but a large download hangs. What is the cause?

Answer: This is an MTU black hole. The server sends full 1448 byte segments that do not fit the path MTU of 1400, and the ICMP fragmentation needed message is filtered, so the server never learns the size and keeps the same segment size on each retransmission. Allow ICMP or clamp the MSS.

## Q8 Why does the service stop accepting work after some hours?

Answer: The host has 3812 sockets in CLOSE-WAIT. The remote side closed its end, but the application never calls close, so it leaks file descriptors. The process has 3860 open descriptors with a limit of 4096. Fix the code so that it closes each socket, then watch the descriptor count.
