"""Module 13 lab: residency checks, PCI DSS scope and a control-to-regulation map (teaching assumptions)."""
import reg as G


def main():
    print('1. Cross-border flows (simplified rules; confirm with legal and privacy teams)')
    for ds, dest, purpose, sg in G.FLOWS:
        status, why = G.check_flow(ds, dest, sg)
        home = G.JURISDICTION[G.DATASETS[ds][0]]
        print(f'   {status:<6} {ds:<13} {home}->{G.JURISDICTION[dest]:<3} {purpose:<18} {why}')

    cde, conn = G.pci_scope(G.SYSTEMS)
    print(f'\n2. PCI DSS scope before tokenisation: CDE {len(cde)} ({", ".join(sorted(cde))}), connected {len(conn)} ({", ".join(sorted(conn))})')
    after = G.tokenised(G.SYSTEMS)
    _, conn_t = G.pci_scope(after)
    print(f'   tokenisation only: connected {len(conn_t)} ({", ".join(sorted(conn_t))}): the lake is still connected')
    cde2, conn2 = G.pci_scope(after, segmented={('card_txns_db', 'bronze_lake')})
    print(f'   after tokenisation and segmentation: CDE {len(cde2)} ({", ".join(sorted(cde2))}), connected {len(conn2)} ({", ".join(sorted(conn2))})')
    print(f'   systems in scope: {len(cde) + len(conn)} -> {len(cde2) + len(conn2)}; the lake, features and dashboards are out (assessor to confirm)')

    reqs = G.coverage()
    print(f'\n3. {len(G.CONTROLS)} controls support {len(reqs)} requirements '
          f'({sum(len(v) for v in reqs.values()) / len(G.CONTROLS):.1f} requirements per control on average)')
    for reg in ('GDPR', 'BCBS239', 'PCI DSS'):
        rs = sorted(r for r in reqs if r.startswith(reg))
        evidenced = [r for r in rs if any(ev for _, ev in reqs[r])]
        print(f'   {reg:<8} {len(evidenced)}/{len(rs)} requirements with evidence')
        for r in rs:
            if r not in evidenced:
                print(f'            gap: {r} (controls without evidence: {", ".join(c for c, _ in reqs[r])})')
    missing = [c for c, (_, ev) in G.CONTROLS.items() if not ev]
    print(f'   controls to evidence first: {", ".join(missing)}')


if __name__ == '__main__':
    main()
