;; Run with the same Chez as the compiler. Only the probe copy of the
;; emitted selector is rewritten. The ordinary executable is checked first.
(import (chezscheme))

(define (require ok . context)
  (unless ok (apply error 'measurement "failed invariant" context)))

;; An ordered interpreter, independent of the Idriç generator and case tree.
;; Each row carries three constraints, an action and a result. A false
;; constraint accepts every input. Enumerate tuples only for verification.
(define (rules shape tags)
  (append
    (if (eq? shape 'dense)
        (map (lambda (n)
               (let-values ([(pair tag) (div-and-mod n tags)])
                 (list (div pair 7) (+ 1 (mod pair 7)) tag n n)))
             (iota (* 14 tags)))
        (append
          '((#f 1 #f 1 1) (#f 2 #f 2 2) (#f 3 #f 3 3)
            (#f 4 #f 4 4) (#f 5 #f 5 5) (#f 6 #f 6 6) (0 7 #f 7 7))
          (map (lambda (t) (list 1 7 t (+ 100 t) (+ 7 t)))
               (iota (if (eq? shape 'fixed) 2 (- tags 1))))
          '((1 7 #f 900 99))))
    '((#f #f #f 999 999))))

(define (interpret rows input)
  (let ([selected
         (find (lambda (row)
                 (for-all (lambda (p x) (or (not p) (= p x)))
                          (list-head row 3) input))
               rows)])
    (apply format "~d/~d" (list-tail selected 3))))

(define (read-lines path)
  (call-with-input-file path
    (lambda (port)
      (let loop ([lines '()])
        (let ([line (get-line port)])
          (if (eof-object? line) (reverse lines) (loop (cons line lines))))))))

(define (starts? prefix text)
  (and (<= (string-length prefix) (string-length text))
       (string=? prefix (substring text 0 (string-length prefix)))))

(define (count fragment text)
  (let ([n (string-length fragment)] [end (string-length text)])
    (let loop ([i 0] [hits 0])
      (cond [(> (+ i n) end) hits]
            [(string=? fragment (substring text i (+ i n)))
             (loop (+ i n) (+ hits 1))]
            [else (loop (+ i 1) hits)]))))

(define (unique prefix lines)
  (let ([found (filter (lambda (line) (starts? prefix line)) lines)])
    (require (= (length found) 1) prefix (length found))
    (car found)))

(define (bytes line) (bytevector-length (string->utf8 line)))
(define (size path)
  (call-with-port (open-file-input-port path) file-length))

;; Measure only the runtime invocation for the selector. Each "Picked"
;; records one match with a nonempty column list, even for a variable.
(define (tree-cost)
  (let ([beginning "LOG compile.casetree:5: Making run time definition for Main.select_row"]
        [ending "LOG compile.casetree.measure:15: "])
    (let loop ([lines (read-lines "tree.log")] [inside #f] [picks 0] [defaults 0])
      (require (pair? lines) 'incomplete-tree-log)
      (let ([line (car lines)])
        (cond [(not inside) (loop (cdr lines) (string=? line beginning) 0 0)]
              [(starts? ending line)
               (let ([edges (string->number (substring line (string-length ending) (string-length line)))])
                 (require (and edges (positive? picks) (positive? defaults)) 'tree-counts)
                 (list picks edges defaults))]
              [(starts? "Runtime tree for Main.select_row:" line)
               (loop (cdr lines) 'tree picks 0)]
              [else (loop (cdr lines) inside
                          (+ picks (if (starts? "LOG compile.casetree.pick:25:" line) 1 0))
                          (+ defaults (if (and (eq? inside 'tree)
                                               (= 2 (count " 999)" line))) 1 0)))])))))

;; Surround each executed comparison with a write to a separate trace.
;; Only the degree gets decomposed into predecessor temporaries here.
(define (probe selector)
  (let* ([definition (read (open-input-string selector))]
         [function (caddr definition)]
         [args (cadr function)])
    (define (walk exp)
      (cond [(not (pair? exp)) exp]
            [(eq? (car exp) 'equal?)
             (let ([axis (cond [(eq? (cadr exp) (car args)) "m"]
                               [(eq? (cadr exp) (caddr args)) "t"]
                               [else "d"])])
               `(begin (display ,axis (current-error-port)) ,exp))]
            [else (map walk exp)]))
    (require (and (eq? 'lambda (car function)) (>= (length args) 3)
                  (zero? (count "(case " selector))) selector)
    `(define Main-select_row
       (lambda ,args
         (display "|" (current-error-port))
         ,(walk (caddr function))))))

(define (instrument lines selector)
  (call-with-output-file "probe.ss"
    (lambda (out)
      (for-each (lambda (line)
                  (if (string=? line selector)
                      (write (probe selector) out)
                      (display line out))
                  (newline out)) lines))))

(define (quote-path path)
  (require (not (memv #\' (string->list path))) path)
  (string-append "'" path "'"))

(define (run command)
  (require (= (system command) 0) command))

(define (milliseconds)
  (let ([t (current-time 'time-monotonic)])
    (+ (* 1000 (time-second t)) (div (time-nanosecond t) 1000000))))

(define (verify shape tags strict?)
  (let* ([ordered (rules shape tags)]
         [inputs (map (lambda (n)
                        (let-values ([(pair tag) (div-and-mod n tags)])
                          (list (div pair 9) (mod pair 9) tag)))
                      (iota (* 18 tags)))]
         [actual (read-lines "observed")]
         [trace (call-with-input-file "paths" get-string-all)]
         [checks (read-lines "instrumented")]
         [parts (let ([port (open-input-string trace)])
                  (require (eqv? (get-char port) #\|) trace)
                  (let loop ([path '()] [done '()])
                    (let ([c (get-char port)])
                      (cond [(eof-object? c) (reverse (cons path done))]
                            [(eqv? c #\|) (loop '() (cons path done))]
                            [else (require (memv c '(#\d #\m #\t)) c)
                                  (loop (cons c path) done)]))))])
    (require (and (= (length actual) (length inputs) (length parts))
                  (equal? checks actual)) 'row-count-or-replay)
    (let ([uniform 0] [exception 0] [other-tags 0] [exception-tags 0])
      (for-each
        (lambda (input output path)
          (require (and (memv #\d path) (string=? output (interpret ordered input))) input output)
          (let ([tag-tests (length (filter (lambda (c) (eqv? c #\t)) path))])
            (when (<= 1 (cadr input) 7)
              (set! uniform (+ uniform (length path))))
            (if (equal? (list-head input 2) '(1 7))
                (begin (require (positive? tag-tests) 'missing-tag-test input)
                       (set! exception (+ exception (length path)))
                       (set! exception-tags (+ exception-tags tag-tests)))
                (set! other-tags (+ other-tags tag-tests)))))
        inputs actual parts)
      (when (and strict? (not (eq? shape 'dense)))
        (require (zero? other-tags) 'irrelevant-tag-tests other-tags))
      (list uniform exception other-tags exception-tags))))

(define (compact? shape tags alternatives)
  (<= 1 alternatives (+ 10 (if (eq? shape 'fixed) 2 (- tags 1)))))

(define (measure compiler generator shape tags strict?)
  (let ([fixture (format "~a~d" shape tags)])
    (mkdir fixture)
    (current-directory fixture)
    (run (format "~a ~a > Main.idric" generator fixture))
    (let ([start (milliseconds)])
      (run (string-append compiler " --cg chez --dumpcases cases Main.idric -o sample > compile.log"))
      (let ([elapsed (- (milliseconds) start)])
        (run "build/exec/sample > observed")
        (run (string-append compiler " --cg idric-one-step Main.idric -o handoff > one-step.log"))
        ;; Force a fresh elaboration for compiler-work counts. Exclude the
        ;; cost of logging and of emitting the handoff from the timer.
        (run (string-append compiler " --build-dir trace-build --log compile.casetree:5"
                            " --log compile.casetree.pick:25 --log compile.casetree.measure:15"
                            " --check Main.idric > tree.log 2>&1"))
        (let* ([cases (unique "Main.select_row = " (read-lines "cases"))]
               [handoff (read-lines "build/exec/handoff")]
               [one (apply string-append
                       (cons (unique "Main.select_row = " handoff)
                             (filter (lambda (s) (starts? "Main.{select_row:" s)) handoff)))]
               [source (read-lines "build/exec/sample_app/sample.ss")]
               [selector (unique "(define Main-select_row " source)]
               [alts (count "(%constcase" cases)]
               [fallbacks (count "Main-announce 999 999" selector)])
          (require (= alts (count "%constalt(" one) (count "(equal? " selector))
                   'case-one-step-chez alts)
          (when (and (eq? shape 'fixed) (> tags 4))
            (require
              (string=? selector (unique "(define Main-select_row "
                                  (read-lines "../fixed4/build/exec/sample_app/sample.ss")))
              'grew-with-unused-tags fixture))
          (instrument source selector)
          (run "scheme --program probe.ss > instrumented 2> paths")
          (let ([costs (verify shape tags strict?)])
            (when (and strict? (not (eq? shape 'dense)))
              (require (compact? shape tags alts) 'expanded-tree alts))
            (display (format "~a" fixture))
            (for-each (lambda (n) (printf "\t~a" n))
                      (append (tree-cost) (list alts fallbacks (bytes cases) (bytes one)
                                    (bytes selector) (size "build/exec/sample_app/sample.so")
                                    elapsed) costs))
            (newline)
            (flush-output-port)))))
    (current-directory "..")))

;; Compile two negative controls. Expand all 448 valid tuples with the
;; original observable results. Separately drop just the mark1 exception.
;; Neither a good trace alone nor a small selector alone suffices.
(define (controls compiler)
  (let* ([original (read-lines "sparse32/Main.idric")]
         [expected (read-lines "sparse32/observed")]
         [ordered (rules 'sparse 32)]
         [expanded
          (map (lambda (i)
                 (let* ([m (div i 224)] [d (+ 1 (mod (div i 32) 7))] [t (mod i 32)]
                        [answer (interpret ordered (list m d t))])
                   (format "select_row ~a_key ~a mark~a = announce ~a"
                           (if (= m 0) "major" "minor") d t
                           (list->string (map (lambda (c) (if (char=? c #\/) #\space c))
                                              (string->list answer))))))
               (iota 448))])
    (define (check label lines should-match?)
      (mkdir label)
      (current-directory label)
      (call-with-output-file "Main.idric" (lambda (port)
        (for-each (lambda (s) (display s port) (newline port)) lines)))
      (run (string-append compiler " --cg chez --dumpcases cases Main.idric -o sample > compile.log"))
      (run "build/exec/sample > observed")
      (let ([alts (count "(%constcase" (unique "Main.select_row = " (read-lines "cases")))]
            [matches? (equal? expected (read-lines "observed"))])
        (require (and (eq? matches? should-match?)
                      (not (eq? matches? (compact? 'sparse 32 alts))))
                 label matches? alts)
        (fprintf (current-error-port) "~a: same trace ~a, ~d alternatives\n" label matches? alts))
      (current-directory ".."))
    (check "expanded"
      (apply append
        (map (lambda (s)
               (cond [(starts? "select_row _ 1 " s) expanded]
                     [(or (starts? "select_row _ _ _" s) (starts? "select_row :" s)) (list s)]
                     [(starts? "select_row " s) '()]
                     [else (list s)]))
             original)) #t)
    (check "dropped"
      (filter (lambda (s) (not (starts? "select_row minor_key 7 mark1 " s))) original) #f)))

(define (main root executable destination strict?)
  (for-each (lambda (p) (require (starts? "/" p) p)) (list root executable destination))
  (let* ([support (string-append root "/_")]
         [bin (string-append support "/.tools/bin")]
         [compiler (string-append "scheme --script " (quote-path executable))]
         [generator (string-append destination "/build/exec/generate")])
    (putenv "CHEZ" (string-append bin "/scheme"))
    (putenv "PATH" (string-append bin ":" (getenv "PATH")))
    (putenv "IDRIS2_PREFIX" (string-append support "/bootstrap-build"))
    (putenv "IDRIS2_PATH" "")
    (putenv "LD_LIBRARY_PATH" (path-parent executable))
    (mkdir destination)
    (current-directory destination)
    (run (format "cp ~a Generate.idric"
                 (quote-path (string-append root "/examples/autogenerated/sparse-case-branches/Generate.idric"))))
    (run (string-append compiler " --version > compiler-version"))
    (run (string-append compiler " --cg chez Generate.idric -o generate > generate.log"))
    (printf "fixture\tpicks\traw_edges\traw_rejects\talts\tdirect_rejects\tcases_B\tone_step_B\tselector_B\tprogram_so_B\tcompile_ms\tuniform_tests\texception_tests\tother_tag_tests\texception_tag_tests\n")
    (for-each (lambda (job) (measure compiler (quote-path generator) (car job) (cadr job) strict?))
              '((fixed 4) (fixed 32) (fixed 64) (sparse 4) (sparse 32) (dense 4) (dense 32)))
    (when strict? (controls compiler))))

(let ([args (command-line-arguments)])
  (require (and (= (length args) 4) (member (cadddr args) '("baseline" "candidate"))) args)
  (main (car args) (cadr args) (caddr args) (string=? (cadddr args) "candidate")))
