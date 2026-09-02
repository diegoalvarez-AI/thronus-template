# Executores

Diretório de manifestos `*.executor.json`. A TCA descobre por varredura: este
diretório, que acompanha o pacote, e `executores/` na raiz do projeto.

**Vem vazio de propósito.** A metodologia não embarca executor de tecnologia
nenhuma; embarcar um seria escolher stack pelo projeto. Sem executor compatível
o item de setup vira `MANUAL_ACTION_REQUIRED` — que não é capability satisfeita
e continua bloqueando o gate que exigir aquele binding.

## Manifesto

```json
{
  "executor_id": "identificador-unico",
  "tipo": "SetupExecutor | VerificationExecutor | EvidenceCollector | ArtifactStoreAdapter",
  "supported_capabilities": ["relational_database"],
  "supported_binding_types": ["*"],
  "supported_control_types": [],
  "can_plan": true,
  "can_apply": true,
  "can_verify": false,
  "can_collect_evidence": false
}
```

`*` é curinga e sempre perde para quem nomeia a capability. Empate resolve pelo
`executor_id`, para que a mesma arquitetura planeje igual em qualquer máquina.
