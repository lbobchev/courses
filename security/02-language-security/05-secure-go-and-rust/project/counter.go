package fileservice

// TODO(2): make Counter safe for use from many goroutines. Use sync/atomic or sync.Mutex.
type Counter struct {
	n int64
}

func (c *Counter) Increment() {
	c.n++
}

func (c *Counter) Value() int64 {
	return c.n
}
