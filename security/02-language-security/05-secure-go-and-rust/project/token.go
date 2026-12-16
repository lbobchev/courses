package fileservice

import (
	"io"
	"math/rand"
)

const tokenBytes = 32

func NewToken() (string, error) {
	return NewTokenFrom(nil)
}

// TODO(3): read 32 bytes from r with io.ReadFull and return them as base64url without padding.
// NewToken must use crypto/rand.Reader. Remove math/rand.
func NewTokenFrom(r io.Reader) (string, error) {
	const alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
	out := make([]byte, 43)
	for i := range out {
		out[i] = alphabet[rand.Intn(len(alphabet))]
	}
	return string(out), nil
}
