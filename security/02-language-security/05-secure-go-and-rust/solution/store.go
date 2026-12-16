package fileservice

import (
	"errors"
	"io"
	"os"
)

const MaxFileSize = 1 << 20

var ErrTooLarge = errors.New("file is too large")

type Store struct {
	root *os.Root
}

func OpenStore(dir string) (*Store, error) {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return nil, err
	}
	return &Store{root: root}, nil
}

func (s *Store) Close() error {
	return s.root.Close()
}

func (s *Store) Read(name string) ([]byte, error) {
	f, err := s.root.Open(name)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	data, err := io.ReadAll(io.LimitReader(f, MaxFileSize+1))
	if err != nil {
		return nil, err
	}
	if len(data) > MaxFileSize {
		return nil, ErrTooLarge
	}
	return data, nil
}

func (s *Store) Write(name string, data []byte) error {
	if len(data) > MaxFileSize {
		return ErrTooLarge
	}
	f, err := s.root.Create(name)
	if err != nil {
		return err
	}
	if _, err := f.Write(data); err != nil {
		f.Close()
		return err
	}
	return f.Close()
}
