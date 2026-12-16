package main

import (
	"fmt"
	"sync"
	"time"
)

type Job struct {
	ID       int
	Workload int
}

type Result struct {
	ID        int
	WorkerID  int
	Processed bool
}

func worker(id int, jobs <-chan Job, results chan<- Result) {
	for j := range jobs {
		fmt.Printf("Worker %d processing job %d (workload: %dms)\n", id, j.ID, j.Workload)
		time.Sleep(time.Duration(j.Workload) * time.Millisecond)
		results <- Result{ID: j.ID, WorkerID: id, Processed: true}
	}
}

func main() {
	numJobs := 20
	numWorkers := 3

	jobs := make(chan Job, numJobs)
	results := make(chan Result, numJobs)

	var wg sync.WaitGroup
	for i := 1; i <= numWorkers; i++ {
		wg.Go(func() { worker(i, jobs, results) })
	}

	for i := 1; i <= numJobs; i++ {
		jobs <- Job{ID: i, Workload: 50 + i*10}
	}
	close(jobs)

	wg.Wait()
	close(results)

	fmt.Println("\nResults:")
	for r := range results {
		fmt.Printf("  Job %d processed by worker %d\n", r.ID, r.WorkerID)
	}
}
