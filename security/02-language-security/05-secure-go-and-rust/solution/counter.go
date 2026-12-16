package fileservice

import "sync/atomic"

type Counter struct {
	n atomic.Int64
}

func (c *Counter) Increment() {
	c.n.Add(1)
}

func (c *Counter) Value() int64 {
	return c.n.Load()
}
