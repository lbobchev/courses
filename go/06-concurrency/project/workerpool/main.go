package main

import (
	"fmt"
	"sync"
	"time"
)

// TODO: Define a Job struct with ID int and Workload int
// TODO: Define a Result struct with ID int, WorkerID int, and Processed bool

// TODO: Implement worker(id int, jobs <-chan Job, results chan<- Result)
//   - Range over jobs channel
//   - Simulate work with time.Sleep(time.Duration(j.Workload) * time.Millisecond)
//   - Send Result to results channel

func main() {
	numJobs := 20
	numWorkers := 3

	// TODO: Create buffered channels for jobs (cap numJobs) and results (cap numJobs)

	// TODO: Start numWorkers goroutines, each running worker() through wg.Go

	// TODO: Send numJobs jobs to jobs channel, then close it

	// TODO: Wait for all workers with wg.Wait()

	// TODO: Close results channel

	// TODO: Collect and print results
}
