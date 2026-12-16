package fileservice

import (
	"errors"
	"math"
)

var ErrOverflow = errors.New("value out of range")

func ToUint16(n int) (uint16, error) {
	if n < 0 || n > math.MaxUint16 {
		return 0, ErrOverflow
	}
	return uint16(n), nil
}

func AddSizes(a, b int) (int, error) {
	if a < 0 || b < 0 || a > math.MaxInt-b {
		return 0, ErrOverflow
	}
	return a + b, nil
}
