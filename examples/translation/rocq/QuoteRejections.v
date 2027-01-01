(* Each diagnostic must come from the emitter. A plugin error or failed
   elaboration is not a successful rejection. *)
From MetaRocq.Utils Require Import utils.
From MetaRocq.Template Require Import Loader Ast TemplateMonad.
Require Import ProofTerms IdricEmitter.
Import MonadNotation.
Open Scope monad.

Definition sealed_identity (A : Type) (x : A) : A.
Proof. exact x. Qed.

Axiom missing_body : forall A : Type, A -> A.
Definition uses_global (A : Type) (x : A) := missing_body A x.
Definition logical_sort := Prop.
Definition strict_logical_sort := SProp.

Definition rejection (quoted : Ast.Env.program) : TemplateMonad unit :=
  match render_quoted_definition 512 "should_reject" quoted with
  | IdricRejected reason => tmMsg ("REJECT " ^ reason)
  | IdricCandidate _ _ => tmFail "Unexpected translation of unsupported input"
  end.

MetaRocq Run (
  sealed <- tmQuoteRecTransp sealed_identity false ;;
  rejection sealed ;;
  missing <- tmQuoteRecTransp missing_body false ;;
  rejection missing ;;
  dependency <- tmQuoteRecTransp uses_global false ;;
  rejection dependency ;;
  logical <- tmQuoteRecTransp logical_sort false ;;
  rejection logical ;;
  strict <- tmQuoteRecTransp strict_logical_sort false ;;
  rejection strict).
