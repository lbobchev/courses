package fileservice

import (
	"crypto/rand"
	"encoding/base64"
	"io"
)

const tokenBytes = 32

func NewToken() (string, error) {
	return NewTokenFrom(rand.Reader)
}

func NewTokenFrom(r io.Reader) (string, error) {
	buf := make([]byte, tokenBytes)
	if _, err := io.ReadFull(r, buf); err != nil {
		return "", err
	}
	return base64.RawURLEncoding.EncodeToString(buf), nil
}
