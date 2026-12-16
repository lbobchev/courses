package fileservice_test

import (
	"bytes"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"

	"example.com/fileservice"
)

func newTree(t *testing.T) (string, *fileservice.Store) {
	t.Helper()
	root := t.TempDir()
	pub := filepath.Join(root, "public")
	if err := os.MkdirAll(filepath.Join(pub, "docs"), 0o755); err != nil {
		t.Fatal(err)
	}
	must(t, os.WriteFile(filepath.Join(pub, "docs", "a.txt"), []byte("alpha"), 0o644))
	must(t, os.WriteFile(filepath.Join(root, "secret.txt"), []byte("secret"), 0o644))
	store, err := fileservice.OpenStore(pub)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { store.Close() })
	return root, store
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func TestReadInsideFolder(t *testing.T) {
	_, store := newTree(t)
	data, err := store.Read("docs/a.txt")
	must(t, err)
	if string(data) != "alpha" {
		t.Fatalf("got %q", data)
	}
}

func TestReadRejectsDotDot(t *testing.T) {
	_, store := newTree(t)
	for _, name := range []string{"../secret.txt", "docs/../../secret.txt", "./../secret.txt"} {
		data, err := store.Read(name)
		if err == nil || len(data) != 0 {
			t.Errorf("%q: want error, got data %q", name, data)
		}
	}
}

func TestReadRejectsAbsolutePath(t *testing.T) {
	root, store := newTree(t)
	if _, err := store.Read(filepath.Join(root, "secret.txt")); err == nil {
		t.Fatal("absolute path was accepted")
	}
}

func TestReadRejectsSymlinkOutside(t *testing.T) {
	root, store := newTree(t)
	pub := filepath.Join(root, "public")
	must(t, os.Symlink(filepath.Join(root, "secret.txt"), filepath.Join(pub, "link.txt")))
	must(t, os.Symlink(root, filepath.Join(pub, "up")))
	if _, err := store.Read("link.txt"); err == nil {
		t.Error("file symlink to outside was followed")
	}
	if _, err := store.Read("up/secret.txt"); err == nil {
		t.Error("directory symlink to outside was followed")
	}
}

func TestReadLimitsFileSize(t *testing.T) {
	root, store := newTree(t)
	big := bytes.Repeat([]byte("x"), fileservice.MaxFileSize+1)
	must(t, os.WriteFile(filepath.Join(root, "public", "big.bin"), big, 0o644))
	if _, err := store.Read("big.bin"); !errors.Is(err, fileservice.ErrTooLarge) {
		t.Fatalf("want ErrTooLarge, got %v", err)
	}
}

func TestWriteInsideAndOutside(t *testing.T) {
	root, store := newTree(t)
	must(t, store.Write("docs/new.txt", []byte("n")))
	got, err := os.ReadFile(filepath.Join(root, "public", "docs", "new.txt"))
	must(t, err)
	if string(got) != "n" {
		t.Fatalf("got %q", got)
	}
	if err := store.Write("../evil.txt", []byte("x")); err == nil {
		t.Error("write outside the folder was accepted")
	}
	if _, err := os.Stat(filepath.Join(root, "evil.txt")); err == nil {
		t.Error("file outside the folder was created")
	}
}

func TestCounterIsSafeForConcurrentUse(t *testing.T) {
	var c fileservice.Counter
	var wg sync.WaitGroup
	for range 50 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for range 200 {
				c.Increment()
			}
		}()
	}
	wg.Wait()
	if got := c.Value(); got != 10000 {
		t.Fatalf("got %d, want 10000", got)
	}
}

func TestTokenFromReaderUsesAllBytes(t *testing.T) {
	src := bytes.NewReader([]byte("\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x0d\x0e\x0f\x10\x11\x12\x13\x14\x15\x16\x17\x18\x19\x1a\x1b\x1c\x1d\x1e\x1f"))
	got, err := fileservice.NewTokenFrom(src)
	must(t, err)
	want := "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8"
	if got != want {
		t.Fatalf("got %q, want %q", got, want)
	}
}

func TestTokenFromShortReaderFails(t *testing.T) {
	if _, err := fileservice.NewTokenFrom(bytes.NewReader([]byte("short"))); err == nil {
		t.Fatal("short reader was accepted")
	}
}

func TestTokensAreUniqueAndUrlSafe(t *testing.T) {
	seen := map[string]bool{}
	for range 2000 {
		tok, err := fileservice.NewToken()
		must(t, err)
		if len(tok) != 43 {
			t.Fatalf("length %d", len(tok))
		}
		if strings.ContainsAny(tok, "+/=") {
			t.Fatalf("not URL safe: %q", tok)
		}
		if seen[tok] {
			t.Fatalf("duplicate token %q", tok)
		}
		seen[tok] = true
	}
}

func TestTokenSourceDoesNotImportMathRand(t *testing.T) {
	src, err := os.ReadFile("token.go")
	must(t, err)
	if strings.Contains(string(src), "math/rand") {
		t.Fatal("token.go imports math/rand")
	}
}

func TestToUint16(t *testing.T) {
	if v, err := fileservice.ToUint16(65535); err != nil || v != 65535 {
		t.Errorf("65535: %d %v", v, err)
	}
	for _, n := range []int{-1, 65536, 1 << 40} {
		if _, err := fileservice.ToUint16(n); !errors.Is(err, fileservice.ErrOverflow) {
			t.Errorf("%d: want ErrOverflow, got %v", n, err)
		}
	}
}

func TestAddSizes(t *testing.T) {
	if v, err := fileservice.AddSizes(2, 3); err != nil || v != 5 {
		t.Errorf("2+3: %d %v", v, err)
	}
	maxInt := int(^uint(0) >> 1)
	for _, c := range [][2]int{{maxInt, 1}, {1, maxInt}, {-1, 5}, {5, -1}} {
		if _, err := fileservice.AddSizes(c[0], c[1]); !errors.Is(err, fileservice.ErrOverflow) {
			t.Errorf("%v: want ErrOverflow, got %v", c, err)
		}
	}
}

func TestRenderPageEscapesHtml(t *testing.T) {
	out, err := fileservice.RenderPage(`<script>alert(1)</script>`, []string{`a"><img src=x onerror=alert(1)>`})
	must(t, err)
	if strings.Contains(out, "<script>") || strings.Contains(out, "<img") {
		t.Fatalf("unescaped markup: %s", out)
	}
	if !strings.Contains(out, "&lt;script&gt;") {
		t.Fatalf("title not escaped: %s", out)
	}
}

func TestRenderPageKeepsStructure(t *testing.T) {
	out, err := fileservice.RenderPage("Files", []string{"a.txt", "b.txt"})
	must(t, err)
	want := `<h1>Files</h1><ul><li><a href="/files/a.txt">a.txt</a></li><li><a href="/files/b.txt">b.txt</a></li></ul>`
	if out != want {
		t.Fatalf("got %s", out)
	}
}
