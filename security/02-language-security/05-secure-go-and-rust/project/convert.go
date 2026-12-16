package fileservice

import "errors"

var ErrOverflow = errors.New("value out of range")

// TODO(4): return ErrOverflow when n is not in 0..65535.
func ToUint16(n int) (uint16, error) {
	return uint16(n), nil
}

// TODO(4): return ErrOverflow when a or b is negative or when the sum does not fit in an int.
func AddSizes(a, b int) (int, error) {
	return a + b, nil
}
