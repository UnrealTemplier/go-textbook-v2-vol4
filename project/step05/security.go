package step05

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/ecdh"
	"crypto/ecdsa"
	"crypto/ed25519"
	"crypto/elliptic"
	"crypto/hmac"
	"crypto/pbkdf2"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"math/big"
	"net/url"
	"slices"
	"strings"
	"time"
)

var (
	ErrUnauthorized   = errors.New("security: unauthorized")
	ErrForbidden      = errors.New("security: forbidden")
	ErrInvalidToken   = errors.New("security: invalid token")
	ErrInvalidSAN     = errors.New("security: missing expected SPIFFE SAN")
	ErrWeakKeyRejected = errors.New("security: key size below minimum")
)

// Bundle хранит тестовую CA и TLS-конфигурацию узла с X.509 URI SAN (SPIFFE).
type Bundle struct {
	CAPool *x509.CertPool
	CACert *x509.Certificate
	CAKey  *ecdsa.PrivateKey
}

func NewTestCA(org string) (*Bundle, error) {
	caKey, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return nil, err
	}
	serial, err := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 62))
	if err != nil {
		return nil, err
	}
	tmpl := &x509.Certificate{
		SerialNumber:          serial,
		Subject:               pkix.Name{Organization: []string{org}, CommonName: org + " Root CA"},
		NotBefore:             time.Now().Add(-time.Minute),
		NotAfter:              time.Now().Add(24 * time.Hour),
		KeyUsage:              x509.KeyUsageCertSign | x509.KeyUsageCRLSign,
		BasicConstraintsValid: true,
		IsCA:                  true,
	}
	der, err := x509.CreateCertificate(rand.Reader, tmpl, tmpl, &caKey.PublicKey, caKey)
	if err != nil {
		return nil, err
	}
	caCert, err := x509.ParseCertificate(der)
	if err != nil {
		return nil, err
	}
	pool := x509.NewCertPool()
	pool.AddCert(caCert)
	return &Bundle{CAPool: pool, CACert: caCert, CAKey: caKey}, nil
}

// IssueServiceCert выпускает сертификат с обязательным SPIFFE URI в SAN (без опоры на CN).
func (b *Bundle) IssueServiceCert(spiffeID string, dnsNames []string) (tls.Certificate, error) {
	u, err := url.Parse(spiffeID)
	if err != nil || u.Scheme != "spiffe" {
		return tls.Certificate{}, fmt.Errorf("invalid SPIFFE URI %q", spiffeID)
	}
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return tls.Certificate{}, err
	}
	serial, err := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 62))
	if err != nil {
		return tls.Certificate{}, err
	}
	tmpl := &x509.Certificate{
		SerialNumber: serial,
		Subject:      pkix.Name{Organization: []string{"RaftKV"}},
		NotBefore:    time.Now().Add(-time.Minute),
		NotAfter:     time.Now().Add(12 * time.Hour),
		KeyUsage:     x509.KeyUsageDigitalSignature | x509.KeyUsageKeyEncipherment,
		ExtKeyUsage:  []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth, x509.ExtKeyUsageClientAuth},
		DNSNames:     dnsNames,
		URIs:         []*url.URL{u},
	}
	der, err := x509.CreateCertificate(rand.Reader, tmpl, b.CACert, &key.PublicKey, b.CAKey)
	if err != nil {
		return tls.Certificate{}, err
	}
	leaf, err := x509.ParseCertificate(der)
	if err != nil {
		return tls.Certificate{}, err
	}
	return tls.Certificate{
		Certificate: [][]byte{der},
		PrivateKey:  key,
		Leaf:        leaf,
	}, nil
}

// ExtractSPIFFEID извлекает первый SPIFFE URI из SAN сертификата (RFC 6125 вместо CN).
func ExtractSPIFFEID(cert *x509.Certificate) (string, error) {
	if cert == nil {
		return "", ErrInvalidSAN
	}
	for _, u := range cert.URIs {
		if u.Scheme == "spiffe" {
			return u.String(), nil
		}
	}
	return "", ErrInvalidSAN
}

// ServerTLSConfig строит строгий mTLS TLS 1.3 с проверкой SPIFFE SAN клиентов.
func (b *Bundle) ServerTLSConfig(serverCert tls.Certificate, allowedSPIFFE []string) *tls.Config {
	return &tls.Config{
		MinVersion:   tls.VersionTLS13,
		Certificates: []tls.Certificate{serverCert},
		ClientAuth:   tls.RequireAndVerifyClientCert,
		ClientCAs:    b.CAPool,
		VerifyPeerCertificate: func(_ [][]byte, verifiedChains [][]*x509.Certificate) error {
			if len(verifiedChains) == 0 || len(verifiedChains[0]) == 0 {
				return ErrInvalidSAN
			}
			id, err := ExtractSPIFFEID(verifiedChains[0][0])
			if err != nil {
				return err
			}
			if len(allowedSPIFFE) > 0 && !slices.Contains(allowedSPIFFE, id) {
				return fmt.Errorf("%w: %s", ErrForbidden, id)
			}
			return nil
		},
	}
}

func (b *Bundle) ClientTLSConfig(clientCert tls.Certificate, serverName string) *tls.Config {
	return &tls.Config{
		MinVersion:   tls.VersionTLS13,
		Certificates: []tls.Certificate{clientCert},
		RootCAs:      b.CAPool,
		ServerName:   serverName,
	}
}

// DeriveSharedAEADKey выполняет обмен ключами X25519 (crypto/ecdh) и возвращает 32-байтовый ключ.
func DeriveSharedAEADKey(priv *ecdh.PrivateKey, peerPub *ecdh.PublicKey) ([]byte, error) {
	secret, err := priv.ECDH(peerPub)
	if err != nil {
		return nil, err
	}
	sum := sha256.Sum256(secret)
	return sum[:], nil
}

// EncryptAEAD шифрует plaintext с помощью AES-256-GCM и случайного nonce из crypto/rand.
func EncryptAEAD(key, plaintext, aad []byte) ([]byte, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	gcm, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}
	nonce := make([]byte, gcm.NonceSize())
	if _, err := rand.Read(nonce); err != nil {
		return nil, err
	}
	return gcm.Seal(nonce, nonce, plaintext, aad), nil
}

func DecryptAEAD(key, ciphertext, aad []byte) ([]byte, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	gcm, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}
	ns := gcm.NonceSize()
	if len(ciphertext) < ns {
		return nil, errors.New("security: ciphertext too short")
	}
	return gcm.Open(nil, ciphertext[:ns], ciphertext[ns:], aad)
}

// GenerateSessionToken использует новый криптографически стойкий crypto/rand.Text() (Go 1.24).
func GenerateSessionToken() string {
	return rand.Text()
}

// HashPasswordPHC сериализует соль и ключ в стандартном PHC-формате с разделителем '$'.
// (В продакшене для паролей предпочтителен golang.org/x/crypto/argon2 с тем же форматом PHC.)
func HashPasswordPHC(password string) (string, error) {
	salt := make([]byte, 16)
	if _, err := rand.Read(salt); err != nil {
		return "", err
	}
	const iters = 100_000
	dk, err := pbkdf2.Key(sha256.New, password, salt, iters, 32)
	if err != nil {
		return "", err
	}
	return fmt.Sprintf(
		"$pbkdf2-sha256$i=%d$%s$%s",
		iters,
		base64.RawStdEncoding.EncodeToString(salt),
		base64.RawStdEncoding.EncodeToString(dk),
	), nil
}

func VerifyPasswordPHC(password, encoded string) (bool, error) {
	parts := strings.Split(encoded, "$")
	if len(parts) != 5 || parts[1] != "pbkdf2-sha256" {
		return false, errors.New("security: invalid PHC hash format")
	}
	var iters int
	if _, err := fmt.Sscanf(parts[2], "i=%d", &iters); err != nil || iters < 10_000 {
		return false, errors.New("security: invalid PHC iteration count")
	}
	salt, err := base64.RawStdEncoding.DecodeString(parts[3])
	if err != nil {
		return false, err
	}
	wantDK, err := base64.RawStdEncoding.DecodeString(parts[4])
	if err != nil {
		return false, err
	}
	gotDK, err := pbkdf2.Key(sha256.New, password, salt, iters, len(wantDK))
	if err != nil {
		return false, err
	}
	return subtle.ConstantTimeCompare(gotDK, wantDK) == 1, nil
}

// VerifyHMACSHA256Hex сравнивает hex-подпись в константном времени с сырым HMAC.
func VerifyHMACSHA256Hex(secret, payload []byte, sigHex string) bool {
	got, err := decodeHex(sigHex)
	if err != nil {
		return false
	}
	mac := hmac.New(sha256.New, secret)
	mac.Write(payload)
	want := mac.Sum(nil)
	return subtle.ConstantTimeCompare(got, want) == 1
}

func decodeHex(s string) ([]byte, error) {
	if len(s)%2 != 0 {
		return nil, errors.New("odd hex length")
	}
	out := make([]byte, len(s)/2)
	for i := 0; i < len(s); i += 2 {
		hi, ok1 := fromHexChar(s[i])
		lo, ok2 := fromHexChar(s[i+1])
		if !ok1 || !ok2 {
			return nil, errors.New("invalid hex char")
		}
		out[i/2] = (hi << 4) | lo
	}
	return out, nil
}

func fromHexChar(c byte) (byte, bool) {
	switch {
	case '0' <= c && c <= '9':
		return c - '0', true
	case 'a' <= c && c <= 'f':
		return c - 'a' + 10, true
	case 'A' <= c && c <= 'F':
		return c - 'A' + 10, true
	default:
		return 0, false
	}
}

// RegisteredClaims задаёт стандартные поля JWT без дублирования json:"sub".
type RegisteredClaims struct {
	Issuer    string `json:"iss,omitempty"`
	Subject   string `json:"sub,omitempty"`
	Audience  string `json:"aud,omitempty"`
	ExpiresAt int64  `json:"exp,omitempty"`
}

type RaftClaims struct {
	RegisteredClaims
	Role   string `json:"role"`
	Tenant string `json:"tenant,omitempty"`
}

// SignEdDSAJWT выпускает компактный JWT с алгоритмом EdDSA (Ed25519).
func SignEdDSAJWT(priv ed25519.PrivateKey, claims RaftClaims) (string, error) {
	hdrJSON, _ := json.Marshal(map[string]string{"alg": "EdDSA", "typ": "JWT"})
	plJSON, err := json.Marshal(claims)
	if err != nil {
		return "", err
	}
	signingInput := base64.RawURLEncoding.EncodeToString(hdrJSON) + "." +
		base64.RawURLEncoding.EncodeToString(plJSON)
	sig := ed25519.Sign(priv, []byte(signingInput))
	return signingInput + "." + base64.RawURLEncoding.EncodeToString(sig), nil
}

func VerifyEdDSAJWT(pub ed25519.PublicKey, token string, now time.Time) (RaftClaims, error) {
	parts := strings.Split(token, ".")
	if len(parts) != 3 {
		return RaftClaims{}, ErrInvalidToken
	}
	hdrRaw, err := base64.RawURLEncoding.DecodeString(parts[0])
	if err != nil {
		return RaftClaims{}, ErrInvalidToken
	}
	var hdr struct {
		Alg string `json:"alg"`
	}
	if err := json.Unmarshal(hdrRaw, &hdr); err != nil || hdr.Alg != "EdDSA" {
		return RaftClaims{}, ErrInvalidToken
	}
	sig, err := base64.RawURLEncoding.DecodeString(parts[2])
	if err != nil {
		return RaftClaims{}, ErrInvalidToken
	}
	if !ed25519.Verify(pub, []byte(parts[0]+"."+parts[1]), sig) {
		return RaftClaims{}, ErrInvalidToken
	}
	plRaw, err := base64.RawURLEncoding.DecodeString(parts[1])
	if err != nil {
		return RaftClaims{}, ErrInvalidToken
	}
	var claims RaftClaims
	if err := json.Unmarshal(plRaw, &claims); err != nil {
		return RaftClaims{}, ErrInvalidToken
	}
	if claims.ExpiresAt == 0 || now.Unix() >= claims.ExpiresAt {
		return RaftClaims{}, ErrInvalidToken
	}
	return claims, nil
}

// AuthorizeRBAC_ABAC проверяет роль и принадлежность ключа к тенанту (RBAC + ABAC).
func AuthorizeKV(claims RaftClaims, action, key string) error {
	switch claims.Role {
	case "admin":
		return nil
	case "writer":
		if action == "read" || action == "write" {
			if claims.Tenant != "" && !strings.HasPrefix(key, claims.Tenant+":") {
				return ErrForbidden
			}
			return nil
		}
	case "reader":
		if action == "read" {
			if claims.Tenant != "" && !strings.HasPrefix(key, claims.Tenant+":") {
				return ErrForbidden
			}
			return nil
		}
	}
	return ErrForbidden
}
