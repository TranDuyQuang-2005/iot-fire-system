#include "../../firmware/include/provisioning_policy.h"
#include <assert.h>
#include <stdio.h>

using antam::ProvisioningPolicy;
using Owner = ProvisioningPolicy::Owner;

int main() {
  ProvisioningPolicy policy;
  assert(!policy.mayOpenAutomatically(0, false, false, true));
  assert(!policy.mayOpenAutomatically(0, true, true, true));
  assert(!policy.mayOpenAutomatically(0, true, false, false));
  assert(policy.mayOpenAutomatically(0, true, false, true));

  policy.opened(10);
  assert(!policy.mayOpen(10, true));
  assert(policy.available(10, true));
  assert(!policy.authorize(10, false, Owner::Portal));
  assert(policy.authorize(10, true, Owner::Portal));
  assert(!policy.authorize(11, true, Owner::Bluetooth));
  assert(!policy.beginHandshake(11, true));
  assert(policy.authorize(11, true, Owner::Portal));
  assert(!policy.available(12, false));
  assert(policy.available(300009, true));
  assert(!policy.available(300010, true));

  policy.closed(300010);
  assert(!policy.mayOpen(420009, true));
  policy.tick(420010);
  assert(policy.mayOpen(420010, true));
  policy.opened(420010);
  for (uint8_t proof = 0; proof < ProvisioningPolicy::MaxFailedProofs - 1; ++proof) {
    assert(policy.beginHandshake(420011, true));
    policy.rejectedProof();
    assert(policy.available(420011, true));
  }
  policy.rejectedProof();
  assert(!policy.available(420012, true));

  policy.closed(0xfffffff0);
  policy.tick(10);
  assert(!policy.mayOpen(10, true));
  constexpr uint32_t deadline = 0xfffffff0U + ProvisioningPolicy::CooldownMs;
  policy.tick(deadline);
  assert(policy.mayOpen(deadline, true));
  policy.opened(deadline);
  for (uint8_t i = 0; i < ProvisioningPolicy::MaxHandshakeWrites; ++i) {
    assert(policy.beginHandshake(deadline, true));
  }
  assert(!policy.beginHandshake(deadline, true));
  assert(policy.authorize(deadline, true, Owner::Bluetooth));
  assert(!policy.authorize(deadline, true, Owner::Portal));
  assert(!policy.authorize(deadline, true, Owner::Serial));

  puts("PASS automatic eligibility, offline versus station online, single owner, proof and handshake budgets, safety, expiry and wraparound cooldown");
}
