module Test.Main where

import Prelude

import Effect (Effect)
import Effect.Ref as Ref
import Promise as Promise
import Test.Assert (assertEqual)

main :: Effect Unit
main = do
  res <- Ref.new 0
  p <- Promise.new \resolve _reject -> resolve 21
  p2 <- Promise.then_ (\n -> pure (Promise.resolve (n * 2))) p
  void $ Promise.then_
    ( \n -> do
        Ref.write n res
        pure (Promise.resolve unit)
    )
    p2
  pAll <- Promise.all [ Promise.resolve 10, Promise.resolve 32 ]
  void $ Promise.then_
    ( \arr -> do
        assertEqual { actual: arr, expected: [ 10, 32 ] }
        v <- Ref.read res
        assertEqual { actual: v, expected: 42 }
        pure (Promise.resolve unit)
    )
    pAll
