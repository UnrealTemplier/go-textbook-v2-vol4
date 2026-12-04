package step05

import (
	"crypto/ecdh"
	"crypto/ed25519"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestMTLSSPIFFESAN(t *testing.T) {
	t.Parallel()
	ca, err := NewTestCA("RaftKV")
	if err != nil {
		t.Fatalf("NewTestCA: %v", err)
	}
	srvCert, err := ca.IssueServiceCert("spiffe://raftkv.local/ns/prod/sa/raft-node", []string{"127.0.0.1", "localhost"})
	if err != nil {
		t.Fatalf("IssueServiceCert server: %v", err)
	}
	allowedClient, err := ca.IssueServiceCert("spiffe://raftkv.local/ns/prod/sa/gateway", nil)
	if err != nil {
		t.Fatalf("IssueServiceCert client: %v", err)
	}
	rogueClient, err := ca.IssueServiceCert("spiffe://raftkv.local/ns/dev/sa/rogue", nil)
	if err != nil {
		t.Fatalf("IssueServiceCert rogue: %v", err)
	}

	ts := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte("ok"))
	}))
	ts.TLS = ca.ServerTLSConfig(srvCert, []string{"spiffe://raftkv.local/ns/prod/sa/gateway"})
	ts.StartTLS()
	defer ts.Close()

	okClient := &http.Client{Transport: &http.Transport{TLSClientConfig: ca.ClientTLSConfig(allowedClient, "localhost")}}
	resp, err := okClient.Get(ts.URL)
	if err != nil {
		t.Fatalf("expected allowed mTLS client to succeed, got %v", err)
	}
	_ = resp.Body.Close()

	badClient := &http.Client{Transport: &http.Transport{TLSClientConfig: ca.ClientTLSConfig(rogueClient, "localhost")}}
	if _, err := badClient.Get(ts.URL); err == nil {
		t.Fatal("expected rogue SPIFFE identity to be rejected by mTLS")
	}
}

func TestECDHAndAEAD(t *testing.T) {
	t.Parallel()
	aPriv, _ := ecdh.X25519().GenerateKey(rand.Reader)
	bPriv, _ := ecdh.X25519().GenerateKey(rand.Reader)

	k1, err := DeriveSharedAEADKey(aPriv, bPriv.PublicKey())
	if err != nil {
		t.Fatal(err)
	}
	k2, err := DeriveSharedAEADKey(bPriv, aPriv.PublicKey())
	if err != nil {
		t.Fatal(err)
	}

	ct, err := EncryptAEAD(k1, []byte("raft-secret-entry"), []byte("term:7"))
	if err != nil {
		t.Fatal(err)
	}
	pt, err := DecryptAEAD(k2, ct, []byte("term:7"))
	if err != nil || string(pt) != "raft-secret-entry" {
		t.Fatalf("decrypt failed: pt=%q err=%v", pt, err)
	}
}

func TestPasswordPHCAndHMACAndJWT(t *testing.T) {
	t.Parallel()
	if tok := GenerateSessionToken(); len(tok) < 20 {
		t.Fatalf("unexpected short random token: %q", tok)
	}

	phc, err := HashPasswordPHC("correct-horse-battery-staple")
	if err != nil {
		t.Fatal(err)
	}
	ok, err := VerifyPasswordPHC("correct-horse-battery-staple", phc)
	if err != nil || !ok {
		t.Fatalf("expected valid password match, ok=%v err=%v", ok, err)
	}
	bad, _ := VerifyPasswordPHC("wrong-password", phc)
	if bad {
		t.Fatal("expected wrong password to fail")
	}

	sec := []byte("webhook-key")
	mac := hmac.New(sha256.New, sec)
	mac.Write([]byte("1700000000.nonce42"))
	sigHex := hex.EncodeToString(mac.Sum(nil))
	if !VerifyHMACSHA256Hex(sec, []byte("1700000000.nonce42"), sigHex) {
		t.Fatal("expected HMAC hex verification to pass")
	}

	pub, priv, _ := ed25519.GenerateKey(rand.Reader)
	now := time.Unix(1_700_000_000, 0)
	tok, err := SignEdDSAJWT(priv, RaftClaims{
		RegisteredClaims: RegisteredClaims{
			Subject:   "svc-orders",
			ExpiresAt: now.Add(time.Minute).Unix(),
		},
		Role:   "writer",
		Tenant: "acme",
	})
	if err != nil {
		t.Fatal(err)
	}
	claims, err := VerifyEdDSAJWT(pub, tok, now)
	if err != nil || claims.Subject != "svc-orders" {
		t.Fatalf("expected valid JWT for svc-orders, got %+v err=%v", claims, err)
	}
	if err := AuthorizeKV(claims, "write", "acme:orders:1"); err != nil {
		t.Fatalf("expected tenant write allowed: %v", err)
	}
	if err := AuthorizeKV(claims, "write", "other:orders:1"); !errors.Is(err, ErrForbidden) {
		t.Fatalf("expected cross-tenant write ErrForbidden, got %v", err)
	}
}
