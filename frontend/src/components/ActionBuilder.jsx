import React from 'react';
import { Plus, Trash2, Sparkles } from 'lucide-react';
import { JOB_FIELDS, CONCIERGE_FIELDS } from '../constants/fields';

// Default structure for a new field update
const DEFAULT_UPDATE = { field: '', value: '', is_ai: false, ai_prompt: '', update_mode: 'replace' };

const ActionBuilder = ({ action, onChange }) => {
    const currentAction = action || { type: 'highlight', color: 'yellow' };
    const ALL_FIELDS = Array.from(new Set([...JOB_FIELDS, ...CONCIERGE_FIELDS])).sort();

    const handleTypeChange = (type) => {
        let newAction = { type };
        if (type === 'highlight') newAction.color = 'yellow';
        if (type === 'update') { newAction.updates = [{ ...DEFAULT_UPDATE }]; }
        if (type === 'split') { newAction.count = 2; newAction.is_ai_split = false; newAction.ai_split_prompt = ''; newAction.updates = []; }
        onChange(newAction);
    };

    const handleChange = (field, value) => {
        onChange({ ...currentAction, [field]: value });
    };

    // Update Action Handlers
    const handleAddUpdate = () => {
        const updates = [...(currentAction.updates || []), { ...DEFAULT_UPDATE }];
        onChange({ ...currentAction, updates });
    };

    const handleRemoveUpdate = (index) => {
        const updates = currentAction.updates.filter((_, i) => i !== index);
        onChange({ ...currentAction, updates });
    };

    const handleUpdateChange = (index, field, value) => {
        const updates = [...currentAction.updates];
        updates[index] = { ...updates[index], [field]: value };
        onChange({ ...currentAction, updates });
    };

    return (
        <div style={{ background: 'rgba(255,255,255,0.05)', padding: '15px', borderRadius: '8px' }}>
            <div style={{ marginBottom: '1rem' }}>
                <label style={{ display: 'block', marginBottom: '0.5rem' }}>Action Type</label>
                <select
                    className="input-field"
                    value={currentAction.type}
                    onChange={(e) => handleTypeChange(e.target.value)}
                >
                    <option value="highlight">Highlight</option>
                    <option value="delete">Delete</option>
                    <option value="update">Update Record</option>
                    <option value="split">Split Record</option>
                </select>
            </div>

            {currentAction.type === 'highlight' && (
                <div>
                    <label style={{ display: 'block', marginBottom: '0.5rem' }}>Highlight Color</label>
                    <select
                        className="input-field"
                        value={currentAction.color}
                        onChange={(e) => handleChange('color', e.target.value)}
                    >
                        <option value="yellow">Yellow</option>
                        <option value="red">Red</option>
                        <option value="green">Green</option>
                        <option value="blue">Blue</option>
                        <option value="orange">Orange</option>
                    </select>
                </div>
            )}

            {currentAction.type === 'update' && (
                <div>
                    <label style={{ display: 'block', marginBottom: '0.5rem' }}>Field Updates</label>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {currentAction.updates && currentAction.updates.map((update, index) => (
                            <div key={index} style={{ background: 'rgba(0,0,0,0.2)', padding: '10px', borderRadius: '4px' }}>
                                <div style={{ display: 'flex', gap: '10px', marginBottom: '5px' }}>
                                    <div style={{ flex: 1 }}>
                                        <input
                                            className="input-field"
                                            value={update.field}
                                            onChange={(e) => handleUpdateChange(index, 'field', e.target.value)}
                                            placeholder="Field to update"
                                            list="field-options-action"
                                        />
                                    </div>
                                    <div style={{ width: '120px' }}>
                                        <select
                                            className="input-field"
                                            value={update.update_mode || 'replace'}
                                            onChange={(e) => handleUpdateChange(index, 'update_mode', e.target.value)}
                                            title="Update mode"
                                        >
                                            <option value="replace">Replace</option>
                                            <option value="append">Append</option>
                                            <option value="prepend">Prepend</option>
                                        </select>
                                    </div>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                                        <label style={{ fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '5px', cursor: 'pointer' }}>
                                            <input
                                                type="checkbox"
                                                checked={update.is_ai}
                                                onChange={(e) => handleUpdateChange(index, 'is_ai', e.target.checked)}
                                            />
                                            <Sparkles size={14} color={update.is_ai ? '#a78bfa' : '#94a3b8'} /> AI
                                        </label>
                                        <button type="button" className="btn-small-danger" onClick={() => handleRemoveUpdate(index)}>
                                            <Trash2 size={14} />
                                        </button>
                                    </div>
                                </div>
                                {update.is_ai ? (
                                    <textarea
                                        className="input-field"
                                        value={update.ai_prompt}
                                        onChange={(e) => handleUpdateChange(index, 'ai_prompt', e.target.value)}
                                        placeholder="AI Prompt: e.g. Extract the hotel name from the description..."
                                        rows={2}
                                    />
                                ) : (
                                    <input
                                        className="input-field"
                                        value={update.value}
                                        onChange={(e) => handleUpdateChange(index, 'value', e.target.value)}
                                        placeholder="New Value"
                                    />
                                )}
                            </div>
                        ))}
                        <button type="button" className="btn-small" onClick={handleAddUpdate} style={{ alignSelf: 'flex-start' }}>
                            <Plus size={14} /> Add Field Update
                        </button>
                    </div>
                    <datalist id="field-options-action">
                        {ALL_FIELDS.map(field => (
                            <option key={field} value={field} />
                        ))}
                    </datalist>
                </div>
            )}

            {currentAction.type === 'split' && (
                <div>
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem', cursor: 'pointer' }}>
                            <input
                                type="checkbox"
                                checked={currentAction.is_ai_split || false}
                                onChange={(e) => handleChange('is_ai_split', e.target.checked)}
                            />
                            <Sparkles size={16} color={currentAction.is_ai_split ? '#a78bfa' : '#94a3b8'} />
                            Use AI to determine split
                        </label>

                        {currentAction.is_ai_split ? (
                            <div>
                                <textarea
                                    className="input-field"
                                    value={currentAction.ai_split_prompt || ''}
                                    onChange={(e) => handleChange('ai_split_prompt', e.target.value)}
                                    placeholder="AI Prompt: e.g. Split into one row per passenger found in the description..."
                                    rows={3}
                                />
                            </div>
                        ) : (
                            <div>
                                <label style={{ display: 'block', marginBottom: '0.5rem' }}>Split Count</label>
                                <input
                                    type="number"
                                    className="input-field"
                                    value={currentAction.count || 2}
                                    onChange={(e) => handleChange('count', parseInt(e.target.value))}
                                    min="2"
                                    max="10"
                                />
                            </div>
                        )}
                    </div>

                    <div style={{ borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '1rem' }}>
                        <label style={{ display: 'block', marginBottom: '0.5rem' }}>Update Fields on Split Rows</label>
                        <p style={{ fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.5rem' }}>
                            Define updates to apply to the newly created rows.
                        </p>
                        {/* Reuse Update Logic for Split Updates */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                            {currentAction.updates && currentAction.updates.map((update, index) => (
                                <div key={index} style={{ background: 'rgba(0,0,0,0.2)', padding: '10px', borderRadius: '4px' }}>
                                    <div style={{ display: 'flex', gap: '10px', marginBottom: '5px' }}>
                                        <div style={{ flex: 1 }}>
                                            <input
                                                className="input-field"
                                                value={update.field}
                                                onChange={(e) => handleUpdateChange(index, 'field', e.target.value)}
                                                placeholder="Field to update"
                                                list="field-options-action"
                                            />
                                        </div>
                                        <div style={{ width: '120px' }}>
                                            <select
                                                className="input-field"
                                                value={update.update_mode || 'replace'}
                                                onChange={(e) => handleUpdateChange(index, 'update_mode', e.target.value)}
                                                title="Update mode"
                                            >
                                                <option value="replace">Replace</option>
                                                <option value="append">Append</option>
                                                <option value="prepend">Prepend</option>
                                            </select>
                                        </div>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                                            <label style={{ fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '5px', cursor: 'pointer' }}>
                                                <input
                                                    type="checkbox"
                                                    checked={update.is_ai}
                                                    onChange={(e) => handleUpdateChange(index, 'is_ai', e.target.checked)}
                                                />
                                                <Sparkles size={14} color={update.is_ai ? '#a78bfa' : '#94a3b8'} /> AI
                                            </label>
                                            <button type="button" className="btn-small-danger" onClick={() => handleRemoveUpdate(index)}>
                                                <Trash2 size={14} />
                                            </button>
                                        </div>
                                    </div>
                                    {update.is_ai ? (
                                        <textarea
                                            className="input-field"
                                            value={update.ai_prompt}
                                            onChange={(e) => handleUpdateChange(index, 'ai_prompt', e.target.value)}
                                            placeholder="AI Prompt..."
                                            rows={2}
                                        />
                                    ) : (
                                        <input
                                            className="input-field"
                                            value={update.value}
                                            onChange={(e) => handleUpdateChange(index, 'value', e.target.value)}
                                            placeholder="New Value"
                                        />
                                    )}
                                </div>
                            ))}
                            <button type="button" className="btn-small" onClick={handleAddUpdate} style={{ alignSelf: 'flex-start' }}>
                                <Plus size={14} /> Add Field Update
                            </button>
                        </div>
                    </div>
                    <datalist id="field-options-action">
                        {ALL_FIELDS.map(field => (
                            <option key={field} value={field} />
                        ))}
                    </datalist>
                </div>
            )}

            {currentAction.type === 'delete' && (
                <div style={{ color: '#ef4444', fontSize: '0.9rem' }}>
                    This action will remove the record from the final output.
                </div>
            )}
        </div>
    );
};

export default ActionBuilder;
