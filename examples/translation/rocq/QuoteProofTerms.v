(* Standalone recursive quotation probe. Success here only checks that
   MetaRocq can quote these declarations. See qualify.py for the smaller
   set of translations checked by Idriç. *)

From MetaRocq.Template Require Import Loader.
Require Import ProofTerms.

MetaRocq Quote Recursively Definition quoted_identity :=
  (polymorphic_identity).

MetaRocq Quote Recursively Definition quoted_indexed_family :=
  (indexed_list).

MetaRocq Quote Recursively Definition quoted_reflexive_for_every_type :=
  (reflexive_for_every_type).

MetaRocq Quote Recursively Definition quoted_successor_injective :=
  (successor_injective).

MetaRocq Quote Recursively Definition quoted_add_zero_right :=
  (add_zero_right).
