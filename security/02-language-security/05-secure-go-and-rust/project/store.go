package fileservice

import (
	"errors"
	"os"
	"path/filepath"
)

const MaxFileSize = 1 << 20

var ErrTooLarge = errors.New("file is too large")

type Store struct {
	dir string
}

func OpenStore(dir string) (*Store, error) {
	return &Store{dir: dir}, nil
}

func (s *Store) Close() error {
	return nil
}

// TODO(1): open the folder with os.OpenRoot and use Root.Open and Root.Create.
// Return ErrTooLarge for a file or a write of more than MaxFileSize bytes.
func (s *Store) Read(name string) ([]byte, error) {
	return os.ReadFile(filepath.Join(s.dir, name))
}

func (s *Store) Write(name string, data []byte) error {
	return os.WriteFile(filepath.Join(s.dir, name), data, 0o644)
}
