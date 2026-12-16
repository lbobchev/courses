package main

import (
	"fmt"
	"net/http"
	"os"
	"time"
)

type Result struct {
	URL  string
	Size int64
	Err  error
}

func checkURL(url string, timeout time.Duration) Result {
	client := &http.Client{Timeout: timeout}
	resp, err := client.Get(url)
	if err != nil {
		return Result{URL: url, Err: fmt.Errorf("GET %s: %w", url, err)}
	}
	defer resp.Body.Close()
	return Result{URL: url, Size: resp.ContentLength}
}

func main() {
	urls := os.Args[1:]
	if len(urls) == 0 {
		fmt.Println("Usage: urlchecker <url1> <url2> ...")
		return
	}

	results := make(chan Result, len(urls))
	timeout := 10 * time.Second

	for _, u := range urls {
		go func() {
			results <- checkURL(u, timeout)
		}()
	}

	for range urls {
		r := <-results
		if r.Err != nil {
			fmt.Printf("FAIL: %s - %v\n", r.URL, r.Err)
		} else {
			fmt.Printf("OK:   %s - %d bytes\n", r.URL, r.Size)
		}
	}
}
