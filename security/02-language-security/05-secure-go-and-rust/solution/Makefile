.PHONY: test clean vuln

test:
	@sh tools/run-tests.sh

vuln:
	govulncheck ./...

clean:
	@go clean -testcache
	@rm -rf .tmp
