// Valorisation approfondie et faisabilité du financement (SCRUM-106) : calculés par module_valorisation.
import type { Valorisation as V } from '../api'
import { euros, percent } from '../format'
import { Icon } from './ui'

const x = (n: number | null) => (n == null ? '—' : `${n.toFixed(2).replace('.', ',')} x`)

export function Valorisation({ v }: { v: V }) {
  const f = v.financement
  return (
    <section className="card params" aria-label="Valorisation et financement">
      <h2 className="card-title">Valorisation</h2>
      <p className="muted">Prix des titres {euros(v.prix_titres)} + dette nette {euros(v.dette_nette)} = valeur d’entreprise {euros(v.valeur_entreprise)}.</p>
      <div className="table-wrap">
        <table className="data">
          <thead><tr><th>Base</th><th className="num">Montant</th><th className="num">Prix / EBE</th><th className="num">VE / EBE</th></tr></thead>
          <tbody>
            {v.multiples.map((m) => (
              <tr key={m.ebe}><td>{m.ebe}</td><td className="num">{euros(m.montant)}</td>
                <td className="num">{x(m.prix_sur_ebe)}</td><td className="num">{x(m.ve_sur_ebe)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>

      {v.van ? (
        <div className="table-wrap">
          <table className="data">
            <thead><tr><th>VAN au taux de {percent(v.van.taux)}</th><th className="num">Flux</th><th className="num">Facteur</th><th className="num">Flux actualisé</th></tr></thead>
            <tbody>
              {v.van.flux.map((l) => (
                <tr key={l.annee}><td>Année {l.annee}</td><td className="num">{euros(l.flux)}</td>
                  <td className="num">{l.facteur.toFixed(4).replace('.', ',')}</td><td className="num">{euros(l.actualise)}</td></tr>
              ))}
              <tr><td>Prix d’acquisition</td><td /><td /><td className="num">−{euros(v.van.investissement)}</td></tr>
              <tr className="total"><td>VAN{v.van.tri != null && ` · TRI ${percent(v.van.tri)}`}</td><td /><td /><td className="num">{euros(v.van.van)}</td></tr>
            </tbody>
          </table>
        </div>
      ) : <p className="muted">Saisir le WACC et les free cash flows prévisionnels pour obtenir la VAN détaillée.</p>}

      <h2 className="card-title">Faisabilité du financement</h2>
      {f ? (
        <>
          <div className="table-wrap">
            <table className="data">
              <thead><tr><th>Besoins</th><th className="num" /><th>Ressources</th><th className="num" /></tr></thead>
              <tbody>
                <tr><td>Prix des titres</td><td className="num">{euros(f.besoins.prix)}</td><td>Apport</td><td className="num">{euros(f.ressources.apport)}</td></tr>
                <tr><td>BFR</td><td className="num">{euros(f.besoins.bfr)}</td><td>Dette d’acquisition</td><td className="num">{euros(f.ressources.dette)}</td></tr>
                <tr><td>Investissements</td><td className="num">{euros(f.besoins.investissements)}</td><td>Crédit vendeur</td><td className="num">{euros(f.ressources.credit_vendeur)}</td></tr>
                <tr className="total"><td>Total</td><td className="num">{euros(f.besoins.total)}</td><td>Total</td><td className="num">{euros(f.ressources.total)}</td></tr>
              </tbody>
            </table>
          </div>
          <p className="muted">Service de la dette {euros(f.service_dette)} par an · cash-flow disponible {euros(f.cash_flow_disponible)} (EBE normatif − impôt − investissements de maintien).</p>
          <ul className="conf-controls">
            {f.controles.map((c) => (
              <li key={c.libelle} className={c.ok === false ? 'conf-echec' : c.ok ? 'conf-ok' : ''}>
                <Icon name={c.ok === false ? 'cancel' : c.ok ? 'check_circle' : 'help'} size={16} fill />{c.libelle} : {c.detail}
              </li>
            ))}
          </ul>
        </>
      ) : <p className="muted">Saisir l’apport ou la dette d’acquisition (Données à compléter) pour tester le plan de financement.</p>}
    </section>
  )
}
